"""Lightweight domain models used by the orchestration service."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PumpState:
    """Represents the state or command for a single pump."""

    id: str
    is_on: bool
    frequency: float | None = None


@dataclass(frozen=True)
class ScheduleStep:
    """A single timestep containing pump commands."""

    time_index: int
    pump_states: list[PumpState]


@dataclass(frozen=True)
class Schedule:
    """Collection of schedule steps."""

    steps: list[ScheduleStep]


@dataclass(frozen=True)
class ConstraintSummary:
    """Aggregate constraint information for a plan."""

    has_violations: bool = False
    violations: list[str] = field(default_factory=list)

