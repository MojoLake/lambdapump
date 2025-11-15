"""Stub orchestration service for the Stage 2 /decision endpoint."""

from __future__ import annotations

import logging
from config import GENAI_CLIENT, MODEL_NAME

from api.schemas import (
    ConstraintSummary as ApiConstraintSummary,
    DecisionRequest,
    DecisionResponse,
    PumpCommand,
    PumpStatus,
    ScheduleStep as ApiScheduleStep,
)
from models.domain import PumpState, Schedule, ScheduleStep

DEFAULT_FREQUENCY = 0.75
COST_PER_ACTIVE_PUMP = 1.5

logger = logging.getLogger(__name__)


def compute_decision(request: DecisionRequest) -> DecisionResponse:
    """Compute a deterministic baseline schedule response."""
    pump_states = [_pump_status_to_state(status) for status in request.pump_statuses]
    schedule = _generate_default_schedule(
        start_time=request.current_time_index,
        horizon=request.planning_horizon_steps,
        pump_states=pump_states,
    )
    predicted_cost = _compute_dummy_cost(schedule)

    explanation = GENAI_CLIENT.models.generate_content(
        model=MODEL_NAME,
        contents=f"Explain the decision of the pump scheduler in a human-readable format. For now just say: it makes sense, br. gemini",
    )
    logger.info(f"Explanation: {explanation.text}")
    constraint_summary = ApiConstraintSummary(has_violations=False, violations=[])

    return DecisionResponse(
        schedule=_to_response_schedule(schedule),
        predicted_energy_cost=predicted_cost,
        baseline_energy_cost=predicted_cost,
        constraint_summary=constraint_summary,
        explanation=explanation.text,
    )


def _pump_status_to_state(status: PumpStatus) -> PumpState:
    frequency = status.frequency if status.frequency is not None else DEFAULT_FREQUENCY
    applied_frequency = frequency if status.is_on else None
    return PumpState(id=status.id, is_on=status.is_on, frequency=applied_frequency)


def _generate_default_schedule(
    *, start_time: int, horizon: int, pump_states: list[PumpState]
) -> Schedule:
    steps: list[ScheduleStep] = []
    for offset in range(horizon):
        time_index = start_time + offset + 1
        commands = [
            PumpState(id=state.id, is_on=state.is_on, frequency=state.frequency)
            for state in pump_states
        ]
        steps.append(ScheduleStep(time_index=time_index, pump_states=commands))
    return Schedule(steps=steps)


def _compute_dummy_cost(schedule: Schedule) -> float:
    cost = 0.0
    for step in schedule.steps:
        active_pumps = [
            pump
            for pump in step.pump_states
            if pump.is_on and pump.frequency is not None
        ]
        cost += COST_PER_ACTIVE_PUMP * sum(pump.frequency for pump in active_pumps)
    return cost


def _to_response_schedule(schedule: Schedule) -> list[ApiScheduleStep]:
    response_steps: list[ApiScheduleStep] = []
    for step in schedule.steps:
        commands = [
            PumpCommand(id=pump.id, is_on=pump.is_on, frequency=pump.frequency)
            for pump in step.pump_states
        ]
        response_steps.append(
            ApiScheduleStep(time_index=step.time_index, pump_commands=commands)
        )
    return response_steps
