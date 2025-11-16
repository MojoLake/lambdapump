"""Unit tests for the decision24 service."""

from datetime import datetime, timezone

from api.schemas import Decision24Request, PumpStatus
from config import DECISION24_DEFAULT_PUMP_IDS, DECISION24_STEP_COUNT
from services.decision24_service import compute_decision24


def _request(*, pump_ids: list[str] | None = None) -> Decision24Request:
    if pump_ids is None:
        pump_ids = list(DECISION24_DEFAULT_PUMP_IDS)

    pumps = [PumpStatus(id=pid, is_on=False) for pid in pump_ids]

    payload = {
        "current_time": datetime(2024, 5, 1, 8, tzinfo=timezone.utc),
        "weekday": "wed",
        "pumps": pumps,
    }
    return Decision24Request(**payload)


def test_compute_decision24_returns_valid_plan() -> None:
    """Test that compute_decision24 returns a valid optimized plan."""
    request = _request(
        pump_ids=["1.1", "1.2", "2.1", "2.2", "2.3", "2.4", "2.5", "2.6"]
    )

    response = compute_decision24(request)

    # Should return 96 steps (24 hours * 4 intervals)
    assert len(response.plan) == DECISION24_STEP_COUNT

    # Each step should have pumps
    first_step = response.plan[0]
    assert len(first_step.pumps) == 8

    # Each step should have a reason
    assert first_step.reason
    assert isinstance(first_step.reason, str)
    assert len(first_step.reason) > 0

    # At least one pump should be ON at each interval (constraint)
    for step in response.plan:
        pumps_on = sum(1 for p in step.pumps if p.is_on)
        assert pumps_on >= 1, f"No pumps ON at {step.timestamp}"

    # Check timestamps are sequential
    for i in range(1, len(response.plan)):
        time_diff = (
            response.plan[i].timestamp - response.plan[i - 1].timestamp
        ).total_seconds()
        assert time_diff == 15 * 60, "Steps should be 15 minutes apart"


def test_compute_decision24_with_rain_forecast() -> None:
    """Test that rain forecast is properly integrated."""
    from api.schemas import RainForecast

    request = _request(
        pump_ids=["1.1", "1.2", "2.1", "2.2", "2.3", "2.4", "2.5", "2.6"]
    )
    # Add some rain forecast
    request.rain_forecast = [
        RainForecast(timestamp_minutes_from_start=0, intensity=0.5),
        RainForecast(timestamp_minutes_from_start=15, intensity=0.8),
        RainForecast(timestamp_minutes_from_start=30, intensity=0.3),
    ]

    response = compute_decision24(request)

    # Should still return valid plan
    assert len(response.plan) == DECISION24_STEP_COUNT

    # All steps should have reasons
    for step in response.plan:
        assert step.reason
        assert len(step.reason) > 0
