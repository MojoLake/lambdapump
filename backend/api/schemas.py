"""Pydantic schemas for API requests and responses."""
from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response payload for the healthcheck endpoint."""

    status: Literal["ok"] = Field(default="ok", description="Current service status")
    version: str = Field(..., description="Application version string")
    detail: str = Field(..., description="Additional context about service health")


class PumpStatus(BaseModel):
    """State of an incoming pump from the decision request."""

    id: str = Field(..., description="Unique pump identifier")
    is_on: bool = Field(..., description="Whether the pump is currently on")
    frequency: float | None = Field(
        default=None, description="Optional operating frequency when the pump is on"
    )


class PumpCommand(BaseModel):
    """Command emitted for a pump in a schedule step."""

    id: str = Field(..., description="Unique pump identifier")
    is_on: bool = Field(..., description="Whether the pump should be on for the step")
    frequency: float | None = Field(
        default=None,
        description="Optional operating frequency to apply when the pump is on",
    )


class ScheduleStep(BaseModel):
    """Single step in the orchestration schedule."""

    time_index: int = Field(..., description="Discrete time index for the step")
    pump_commands: list[PumpCommand] = Field(
        ..., description="Commands for all pumps at this step"
    )


class ConstraintSummary(BaseModel):
    """Summary of constraint violations, if any."""

    has_violations: bool = Field(
        default=False, description="Indicates whether any constraints were violated"
    )
    violations: list[str] = Field(
        default_factory=list, description="Detailed messages for each violation"
    )


class DecisionRequest(BaseModel):
    """Request payload for the /decision endpoint."""

    current_time_index: int = Field(..., description="Current discrete time index")
    current_L1: float = Field(..., description="Current L1 measurement")
    current_volume: float | None = Field(
        default=None, description="Optional current tunnel volume reading"
    )
    pump_statuses: list[PumpStatus] = Field(
        ..., description="State of each pump at the current timestep"
    )
    planning_horizon_steps: int = Field(
        ..., gt=0, description="Number of future steps to schedule"
    )
    mode: Literal["baseline_only", "with_llm"] = Field(
        ..., description="Controls whether LLM agents participate (stubbed)"
    )


class DecisionResponse(BaseModel):
    """Response payload returning a deterministic baseline decision."""

    schedule: list[ScheduleStep] = Field(
        ..., description="Future pump commands over the requested horizon"
    )
    predicted_energy_cost: float = Field(
        ..., description="Estimated energy cost for the planned schedule"
    )
    baseline_energy_cost: float = Field(
        ..., description="Reference energy cost for the baseline schedule"
    )
    constraint_summary: ConstraintSummary = Field(
        default_factory=ConstraintSummary,
        description="Summary of constraint violations encountered",
    )
    explanation: str = Field(
        ...,
        description="Human-readable description of how the decision was produced",
    )
