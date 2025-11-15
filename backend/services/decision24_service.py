"""Service responsible for the POST /decision24 endpoint."""

from __future__ import annotations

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

    logger.info(
        "Starting 24-hour planning from %s (%s) with %d pumps",
        start_time.isoformat(),
        weekday,
        len(pumps),
    )

    all_steps = []

    # Plan hour by hour (24 iterations)
    for hour in range(24):
        hour_start = start_time + timedelta(hours=hour)

        # Pass previous decisions for context (if any exist)
        previous = all_steps if all_steps else None

        # Plan this hour (4 intervals)
        hour_steps = plan_one_hour(hour_start, weekday, pumps, previous)
        all_steps.extend(hour_steps)

        logger.info(
            "Completed planning for hour %d/%d (%s)",
            hour + 1,
            24,
            hour_start.strftime("%H:%M"),
        )

    if len(all_steps) != 96:
        raise Decision24PlanError(f"Expected 96 total steps, got {len(all_steps)}")

    logger.info("Successfully completed 24-hour plan with %d steps", len(all_steps))
    return Decision24Response(plan=all_steps)


def plan_one_hour(
    hour_start: datetime,
    weekday: str,
    pumps: list[PumpStatus],
    previous_decisions: list[Decision24Step] | None = None,
) -> list[Decision24Step]:
    """Plan pump operations for one hour (4 intervals of 15 minutes each).

    Args:
        hour_start: Start time for this hour
        weekday: Day of the week
        pumps: List of pump statuses
        previous_decisions: Optional list of previous decision steps for context

    Returns:
        List of 4 Decision24Step objects covering the next hour
    """
    prompt = _build_hourly_prompt(hour_start, weekday, pumps, previous_decisions)

    logger.info("Planning hour starting at %s", hour_start.isoformat())
    result = generate_structured_json(prompt=prompt, schema=DECISION24_LLM_SCHEMA)

    # Convert LLM response to Decision24Step objects
    steps = []
    intervals_data = result.payload.get("intervals", [])

    for i, interval_data in enumerate(intervals_data):
        timestamp = hour_start + timedelta(
            minutes=DECISION24_INTERVAL_MINUTES * (i + 1)
        )

        pump_statuses = []
        for pump_data in interval_data.get("pumps", []):
            pump_statuses.append(
                PumpStatus(
                    id=pump_data["id"],
                    is_on=pump_data["is_on"],
                    frequency=None,
                )
            )

        steps.append(
            Decision24Step(
                timestamp=timestamp,
                pumps=pump_statuses,
                reason=interval_data.get("reason", "No reason provided"),
            )
        )

    if len(steps) != 4:
        raise Decision24PlanError(f"Expected 4 intervals from LLM, got {len(steps)}")

    return steps


def _normalize_start_time(raw: datetime) -> datetime:
    tz_aware = raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    return tz_aware.astimezone(timezone.utc)


def _build_hourly_prompt(
    hour_start: datetime,
    weekday: str,
    pumps: list[PumpStatus],
    previous_decisions: list[Decision24Step] | None = None,
) -> str:
    """Build a prompt for planning a single hour (4 intervals of 15 minutes)."""
    pump_ids = [pump.id for pump in pumps]

    prompt = f"""You are a helpful assistant that plans pump operations for a water pumping station.

Current time: {hour_start.isoformat()}
Weekday: {weekday}
Available pumps: {', '.join(pump_ids)}

Task: Plan the next 4 intervals (1 hour total, 15 minutes each).
For each interval, decide which pumps should be ON or OFF, and provide a reason for your decision.
"""

    if previous_decisions:
        prompt += "\n\nPrevious decisions (last few intervals):\n"
        for step in previous_decisions[-8:]:  # Last 8 intervals (2 hours)
            pumps_status = ", ".join(
                [f"{p.id}:{'ON' if p.is_on else 'OFF'}" for p in step.pumps]
            )
            prompt += f"- {step.timestamp.strftime('%H:%M')}: {pumps_status} ({step.reason})\n"

    prompt += """
Consider:
- Avoid running all pumps simultaneously (high energy cost)
- Distribute pump usage evenly to prevent wear
- Maintain continuity with previous decisions when appropriate
PUT EVERYTHING ON!
"""

    return prompt
