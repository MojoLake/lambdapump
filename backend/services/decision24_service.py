"""Service responsible for the POST /decision24 endpoint."""

from __future__ import annotations

import logging
import statistics
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Sequence

from api.schemas import (
    Decision24Metadata,
    Decision24Request,
    Decision24Response,
    Decision24Step,
    Decision24TokenUsage,
    PumpCommand,
)
from config import (
    DECISION24_ASSUMPTIONS,
    DECISION24_DEFAULT_PUMP_IDS,
    DECISION24_DEFAULT_TIMEZONE,
    DECISION24_HEURISTIC_VERSION,
    DECISION24_INTERVAL_MINUTES,
    DECISION24_LLM_SCHEMA,
    DECISION24_PROMPT_TEMPLATE_ID,
    DECISION24_STEP_COUNT,
)
from services.forecast_service import (
    ForecastSeries,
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
    for index, timestamp in enumerate(timeline):
        pump_commands = [
            PumpCommand(id=pump_id, is_on=pump_index % 2 == 0, frequency=None)
            for pump_index, pump_id in enumerate(pump_ids)
        ]
        alternating_steps.append(
            Decision24Step(
                timestamp=timestamp, index=index, pump_commands=pump_commands
            )
        )

    stub_metadata = Decision24Metadata(
        weekday=weekday,
        timezone=timezone_label,
        pump_ids=pump_ids,
        flow_forecast_sample=[],
        electricity_price_sample=[],
        notes="Temporary stub plan: alternating pumps for entire horizon.",
    )

    return Decision24Response(
        start_time=start_time,
        interval_minutes=DECISION24_INTERVAL_MINUTES,
        steps=alternating_steps,
        metadata=stub_metadata,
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


def _build_llm_prompt(
    *,
    start_time: datetime,
    weekday: str,
    timezone_label: str,
    pump_ids: Sequence[str],
    flow_forecast: ForecastSeries,
    price_forecast: ForecastSeries,
) -> str:
    pump_lines = "\n".join(f"- {pump_id}" for pump_id in pump_ids)
    assumptions = "\n".join(f"- {assumption}" for assumption in DECISION24_ASSUMPTIONS)
    flow_summary = _summarize_series(flow_forecast)
    price_summary = _summarize_series(price_forecast)

    prompt = f"""
You are the Decision24 planning agent for wastewater pumps.
Template: {DECISION24_PROMPT_TEMPLATE_ID}

Start (UTC): {start_time.isoformat()}
Weekday: {weekday}
Local timezone: {timezone_label}
Interval minutes: {DECISION24_INTERVAL_MINUTES}
Total steps required: {DECISION24_STEP_COUNT}

Pump identifiers:
{pump_lines}

Shared assumptions:
{assumptions}

Forecast context (15-minute granularity for 24h):
- L1 inflow forecast ({flow_forecast.unit}): {flow_summary}
- Electricity price forecast ({price_forecast.unit}): {price_summary}

Operational guidance:
1. Start with every pump OFF; treat the L1 buffer as empty.
2. Use only the listed pump identifiers and never exceed their count in a single step.
3. Favour rotating pumps and avoid running more than two pumps overnight unless inflow spikes.
4. Emit commands for exactly {DECISION24_STEP_COUNT} steps, with chronological timestamps.
5. Populate `pump_states` with `id`, `is_on`, and optional `frequency` (null allowed when off).

Return JSON that matches the provided schema exactly.
"""
    return prompt.strip()


def _summarize_series(series: ForecastSeries) -> str:
    if not series.values:
        return "no data provided"

    min_value = min(series.values)
    max_value = max(series.values)
    avg_value = statistics.fmean(series.values)
    return f"min {min_value:.2f}, max {max_value:.2f}, avg {avg_value:.2f}"


def _invoke_llm(prompt: str) -> StructuredLLMResult:
    try:
        return generate_structured_json(prompt=prompt, schema=DECISION24_LLM_SCHEMA)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Structured LLM call failed")
        raise Decision24PlanError("Structured LLM call failed") from exc


def _validate_llm_plan(
    payload: dict[str, Any], pump_ids: Sequence[str]
) -> list[list[PumpCommand]]:
    if "steps" not in payload:
        raise Decision24PlanError("LLM payload missing 'steps'.")

    steps = payload["steps"]
    if len(steps) != DECISION24_STEP_COUNT:
        raise Decision24PlanError(
            f"LLM returned {len(steps)} steps, expected {DECISION24_STEP_COUNT}."
        )

    sanitized: list[list[PumpCommand]] = []
    for expected_index, raw_step in enumerate(steps):
        index_value = raw_step.get("index")
        if index_value != expected_index:
            raise Decision24PlanError(
                f"Step index mismatch: expected {expected_index}, got {index_value}."
            )
        pump_states = raw_step.get("pump_states", [])
        commands = _normalize_pump_commands(pump_ids, pump_states)
        sanitized.append(commands)
    return sanitized


def _normalize_pump_commands(
    pump_ids: Sequence[str], raw_states: Iterable[dict[str, Any]]
) -> list[PumpCommand]:
    commands: dict[str, PumpCommand] = {
        pump_id: PumpCommand(id=pump_id, is_on=False, frequency=None)
        for pump_id in pump_ids
    }

    for state in raw_states:
        pump_id = state.get("id")
        if pump_id not in commands:
            raise Decision24PlanError(f"Unknown pump id '{pump_id}' in LLM payload.")
        is_on = bool(state.get("is_on", False))
        frequency = state.get("frequency")
        commands[pump_id] = PumpCommand(id=pump_id, is_on=is_on, frequency=frequency)

    return list(commands.values())


def _to_response_steps(
    commands: list[list[PumpCommand]], timeline: list[datetime]
) -> list[Decision24Step]:
    steps: list[Decision24Step] = []
    for index, pump_commands in enumerate(commands):
        steps.append(
            Decision24Step(
                timestamp=timeline[index],
                index=index,
                pump_commands=pump_commands,
            )
        )
    return steps


def _extract_plan_version(payload: dict[str, Any]) -> str:
    plan_version = payload.get("plan_version")
    return str(plan_version) if plan_version else "unknown"


def _to_token_usage(result: StructuredLLMResult) -> Decision24TokenUsage | None:
    if result.prompt_token_count is None and result.candidate_token_count is None:
        return None
    return Decision24TokenUsage(
        prompt_tokens=result.prompt_token_count,
        completion_tokens=result.candidate_token_count,
    )


def _sample_series(values: Sequence[float], sample_size: int = 4) -> list[float]:
    if not values:
        return []
    head = list(values[: sample_size // 2])
    tail = list(values[-(sample_size // 2) :])
    return head + tail


__all__ = ["Decision24PlanError", "compute_decision24"]
