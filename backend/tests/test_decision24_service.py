"""Unit tests for the decision24 service."""

from datetime import datetime, timezone

from api.schemas import Decision24Request
from config import DECISION24_DEFAULT_PUMP_IDS, DECISION24_STEP_COUNT
from services.decision24_service import compute_decision24


def _request(*, pump_ids: list[str] | None = None) -> Decision24Request:
    payload = {
        "current_time": datetime(2024, 5, 1, 8, tzinfo=timezone.utc),
        "weekday": "wed",
        "timezone": "UTC+02:00",
    }
    if pump_ids is not None:
        payload["pump_ids"] = pump_ids
    return Decision24Request(**payload)


def test_compute_decision24_returns_alternating_pattern() -> None:
    request = _request(pump_ids=["pump-a", "pump-b", "pump-c"])

    response = compute_decision24(request)

    assert len(response.steps) == DECISION24_STEP_COUNT
    first_step = response.steps[0]
    expected_pattern = [index % 2 == 0 for index in range(len(request.pump_ids))]
    assert [command.id for command in first_step.pump_commands] == request.pump_ids
    assert [command.is_on for command in first_step.pump_commands] == expected_pattern
    assert all(
        [command.is_on for command in step.pump_commands] == expected_pattern
        for step in response.steps
    )
    assert response.metadata.plan_version == "stubbed-alternating-v1"
    assert response.metadata.notes


def test_compute_decision24_uses_default_pumps_when_none_provided() -> None:
    request = _request()

    response = compute_decision24(request)

    assert response.metadata.pump_ids == list(DECISION24_DEFAULT_PUMP_IDS)
    assert len(response.steps[0].pump_commands) == len(DECISION24_DEFAULT_PUMP_IDS)
