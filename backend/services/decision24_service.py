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
    rain_forecast = request.rain_forecast

    logger.info(
        "Starting 24-hour planning from %s (%s) with %d pumps and %d rain forecast points",
        start_time.isoformat(),
        weekday,
        len(pumps),
        len(rain_forecast),
    )

    all_steps = []

    # Plan hour by hour (24 iterations)
    for hour in range(24):
        hour_start = start_time + timedelta(hours=hour)

        # Pass previous decisions for context (if any exist)
        previous = all_steps if all_steps else None

        # Get rain forecast for this hour
        hour_rain = _get_hour_rain_forecast(rain_forecast, hour)

        # Plan this hour (4 intervals)
        hour_steps = plan_one_hour(hour_start, weekday, pumps, previous, hour_rain)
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
    rain_forecast: list[tuple[int, float]] | None = None,
) -> list[Decision24Step]:
    """Plan pump operations for one hour (4 intervals of 15 minutes each).

    Args:
        hour_start: Start time for this hour
        weekday: Day of the week
        pumps: List of pump statuses
        previous_decisions: Optional list of previous decision steps for context
        rain_forecast: Optional list of (minutes_into_hour, intensity) tuples

    Returns:
        List of 4 Decision24Step objects covering the next hour
    """
    prompt = _build_hourly_prompt(
        hour_start, weekday, pumps, previous_decisions, rain_forecast
    )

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
    rain_forecast: list[tuple[int, float]] | None = None,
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

    if rain_forecast:
        prompt += "\n\nRain forecast for this hour:\n"
        for minutes, intensity in rain_forecast:
            prompt += f"- +{minutes} min: {intensity:.2f} (0=no rain, 1=heavy rain)\n"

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
- Adjust pump operation based on rain forecast (more rain = more pumping needed)
PUT EVERYTHING ON!
"""

    return prompt


def _get_hour_rain_forecast(
    rain_forecast: list[Any], hour: int
) -> list[tuple[int, float]]:
    """Extract rain forecast for a specific hour (4 intervals).

    Args:
        rain_forecast: List of RainForecast objects
        hour: Hour index (0-23)

    Returns:
        List of (minutes_into_hour, intensity) tuples
    """
    if not rain_forecast:
        return []

    # Each hour has 4 intervals (15 min each)
    start_interval = hour * 4
    end_interval = start_interval + 4

    hour_data = []
    for i in range(start_interval, min(end_interval, len(rain_forecast))):
        if i < len(rain_forecast):
            forecast_point = rain_forecast[i]
            minutes_into_hour = (i - start_interval) * 15
            hour_data.append((minutes_into_hour, forecast_point.intensity))

    return hour_data
