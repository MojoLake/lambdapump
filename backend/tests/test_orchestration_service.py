"""Unit tests for the orchestration service."""
from api.schemas import DecisionRequest, PumpStatus
from services.orchestration_service import DEFAULT_FREQUENCY, compute_decision


def _build_request(
    *,
    planning_steps: int = 3,
    include_missing_frequency: bool = False,
) -> DecisionRequest:
    pump_statuses = [
        PumpStatus(id="pump-a", is_on=True, frequency=0.8 if not include_missing_frequency else None),
        PumpStatus(id="pump-b", is_on=False, frequency=None),
    ]
    return DecisionRequest(
        current_time_index=10,
        current_L1=4.2,
        current_volume=125.0,
        pump_statuses=pump_statuses,
        planning_horizon_steps=planning_steps,
        mode="baseline_only",
    )


def test_compute_decision_produces_schedule_matching_horizon() -> None:
    request = _build_request(planning_steps=4)

    response = compute_decision(request)

    assert len(response.schedule) == request.planning_horizon_steps
    assert all(
        len(step.pump_commands) == len(request.pump_statuses) for step in response.schedule
    )
    assert response.predicted_energy_cost == response.baseline_energy_cost
    assert not response.constraint_summary.has_violations
    assert response.explanation


def test_compute_decision_applies_default_frequency_when_missing() -> None:
    request = _build_request(include_missing_frequency=True)

    response = compute_decision(request)

    first_command = response.schedule[0].pump_commands[0]
    assert first_command.frequency == DEFAULT_FREQUENCY

