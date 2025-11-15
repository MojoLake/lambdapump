"""Service responsible for the POST /decision24 endpoint."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from api.schemas import (
    Decision24Request,
    Decision24Response,
    Decision24Step,
    PumpStatus,
)
from config import (
    DECISION24_DEFAULT_TIMEZONE,
    DECISION24_INTERVAL_MINUTES,
    DECISION24_DEFAULT_PUMP_IDS,
)
from services.forecast_service import (
    get_electricity_price_forecast,
    get_l1_flow_forecast,
)
from services.llm_client import StructuredLLMResult, generate_structured_json

logger = logging.getLogger(__name__)


class Decision24PlanError(RuntimeError):
    """Raised when the LLM payload cannot be reconciled."""


def compute_decision24(request: Decision24Request) -> Decision24Response:
    """Return a validated 24 hour plan powered by the LLM agent."""
    start_time = _normalize_start_time(request.current_time)
    timezone_label = request.timezone or DECISION24_DEFAULT_TIMEZONE
    pump_ids = request.pump_ids or list(DECISION24_DEFAULT_PUMP_IDS)
    weekday = request.weekday

    timeline = _build_timeline(start_time)

    alternating_steps = []
    for timestamp in timeline:
        pump_statuses = [
            PumpStatus(id=pump_id, is_on=pump_index % 2 == 0, frequency=None)
            for pump_index, pump_id in enumerate(pump_ids)
        ]
        alternating_steps.append(
            Decision24Step(
                timestamp=timestamp,
                pumps=pump_statuses,
                reason="Stub plan: alternating pumps for entire horizon.",
            )
        )

    return Decision24Response(
        plan=alternating_steps,
    )

    # The logic below is kept for the future LLM-powered implementation.
    flow_forecast = get_l1_flow_forecast(
        start_time, DECISION24_STEP_COUNT, DECISION24_INTERVAL_MINUTES
    )
    price_forecast = get_electricity_price_forecast(
        start_time, DECISION24_STEP_COUNT, DECISION24_INTERVAL_MINUTES
    )

    prompt = _build_llm_prompt(
        start_time=start_time,
        weekday=weekday,
        timezone_label=timezone_label,
        pump_ids=pump_ids,
        flow_forecast=flow_forecast,
        price_forecast=price_forecast,
    )
    llm_result = _invoke_llm(prompt)

    commands = _validate_llm_plan(llm_result.payload, pump_ids)
    steps = _to_response_steps(commands, timeline)

    metadata = Decision24Metadata(
        weekday=weekday,
        timezone=timezone_label,
        plan_version=_extract_plan_version(llm_result.payload),
        pump_ids=pump_ids,
        token_usage=_to_token_usage(llm_result),
        flow_forecast_sample=_sample_series(flow_forecast.values),
        electricity_price_sample=_sample_series(price_forecast.values),
        notes=llm_result.payload.get("notes"),
    )

    return Decision24Response(
        start_time=start_time,
        interval_minutes=DECISION24_INTERVAL_MINUTES,
        steps=steps,
        metadata=metadata,
    )


def _normalize_start_time(raw: datetime) -> datetime:
    tz_aware = raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    return tz_aware.astimezone(timezone.utc)


def _build_timeline(start_time: datetime) -> list[datetime]:
    return [
        start_time + timedelta(minutes=DECISION24_INTERVAL_MINUTES * (index + 1))
        for index in range(DECISION24_STEP_COUNT)
    ]


def _invoke_llm(prompt: str) -> StructuredLLMResult:
    try:
        return generate_structured_json(prompt=prompt, schema=DECISION24_LLM_SCHEMA)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Structured LLM call failed")
        raise Decision24PlanError("Structured LLM call failed") from exc
