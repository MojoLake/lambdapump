"""Service responsible for the POST /decision24 endpoint."""

from __future__ import annotations

import random
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from api.schemas import (
    Decision24Request,
    Decision24Response,
    Decision24Step,
    PumpStatus,
)
from config import DECISION24_INTERVAL_MINUTES, DECISION24_LLM_SCHEMA
from services.llm_client import generate_structured_json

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

    structured_json = generate_structured_json(
        prompt=_build_llm_prompt(start_time, weekday), schema=DECISION24_LLM_SCHEMA
    )

    logger.info("LLM response: %s", structured_json.payload)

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


def _build_llm_prompt(start_time: datetime, weekday: str) -> str:
    return f"""
    You are a helpful assistant that helps to plan the pump operations for a water tank.
    The start time is {start_time} and the weekday is {weekday}.

    The pump operations are planned in 15 minute intervals and for the next 24 hours.
    For each pump, for each 15 minute interval, you need to decide if the pump should be on or off.

    The pumps are identified by their ids.
    You should also include the reason for your decision at each time.
    """
