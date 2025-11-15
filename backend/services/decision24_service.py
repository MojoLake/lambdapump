"""Service responsible for the POST /decision24 endpoint."""

from __future__ import annotations

import random
import logging
from datetime import datetime, timedelta, timezone

from api.schemas import (
    Decision24Request,
    Decision24Response,
    Decision24Step,
    PumpStatus,
)
from config import (
    DECISION24_INTERVAL_MINUTES,
)
from services.forecast_service import (
    get_electricity_price_forecast,
    get_l1_flow_forecast,
)

logger = logging.getLogger(__name__)


class Decision24PlanError(RuntimeError):
    """Raised when the LLM payload cannot be reconciled."""


def compute_decision24(request: Decision24Request) -> Decision24Response:
    """Return a validated 24 hour plan powered by the LLM agent."""
    start_time = _normalize_start_time(request.current_time)
    pumps = request.pumps
    weekday = request.weekday

    timeline = _build_timeline(start_time)

    alternating_steps = []
    for timestamp in timeline:
        pump_statuses = [
            PumpStatus(id=pump.id, is_on=random.random() < 0.5, frequency=None)
            for i, pump in enumerate(pumps)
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


def _normalize_start_time(raw: datetime) -> datetime:
    tz_aware = raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    return tz_aware.astimezone(timezone.utc)


def _build_timeline(start_time: datetime) -> list[datetime]:
    return [
        start_time + timedelta(minutes=DECISION24_INTERVAL_MINUTES * i)
        for i in range(96)
    ]


# def _invoke_llm(prompt: str) -> StructuredLLMResult:
#     try:
#         return generate_structured_json(prompt=prompt, schema=DECISION24_LLM_SCHEMA)
#     except Exception as exc:  # noqa: BLE001
#         logger.exception("Structured LLM call failed")
#         raise Decision24PlanError("Structured LLM call failed") from exc
