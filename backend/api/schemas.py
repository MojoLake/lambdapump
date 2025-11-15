"""Pydantic schemas for API requests and responses."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from config import (
    DECISION24_DEFAULT_PUMP_IDS,
    DECISION24_DEFAULT_TIMEZONE,
    DECISION24_INTERVAL_MINUTES,
)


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


WeekdayLiteral = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


class Decision24Request(BaseModel):
    """Request payload for the /decision24 endpoint."""

    current_time: datetime = Field(
        ..., description="Plan start timestamp provided in UTC (ISO 8601)."
    )
    weekday: WeekdayLiteral = Field(
        ..., description="Canonical weekday string used for the prompt context."
    )
    timezone: str = Field(
        default=DECISION24_DEFAULT_TIMEZONE,
        description="Local timezone identifier requested by the caller.",
    )
    pump_ids: list[str] = Field(
        default_factory=lambda: list(DECISION24_DEFAULT_PUMP_IDS),
        description="Ordered list of pump identifiers to plan for.",
    )


class Decision24TokenUsage(BaseModel):
    """Token accounting emitted by the structured LLM call."""

    prompt_tokens: int | None = Field(
        default=None, description="Number of tokens consumed by the prompt."
    )
    completion_tokens: int | None = Field(
        default=None, description="Number of tokens emitted by the model."
    )


class Decision24Metadata(BaseModel):
    """Metadata describing how the 24h plan was generated."""

    weekday: WeekdayLiteral = Field(
        ..., description="Weekday applied during normalization."
    )
    timezone: str = Field(
        ..., description="Local timezone reference used for human interpretation."
    )
    heuristic_version: str = Field(
        ..., description="Identifier describing the heuristic/prompt version."
    )
    plan_version: str = Field(
        ..., description="Version string returned by the LLM payload."
    )
    pump_ids: list[str] = Field(
        ..., description="Ordered pump identifiers included in the plan."
    )
    assumptions: list[str] = Field(
        default_factory=list,
        description="Assumption strings supplied to the LLM prompt.",
    )
    token_usage: Decision24TokenUsage | None = Field(
        default=None, description="Token metrics for the structured output call."
    )
    flow_forecast_sample: list[float] = Field(
        default_factory=list,
        description="Sampled subset of the flow-rate forecast shared with the model.",
    )
    electricity_price_sample: list[float] = Field(
        default_factory=list,
        description="Sampled subset of the electricity price forecast.",
    )
    notes: str | None = Field(
        default=None, description="Optional diagnostic notes from the LLM payload."
    )


class Decision24Step(BaseModel):
    """Single 15-minute interval command set for the 24h plan."""

    timestamp: datetime = Field(
        ..., description="End timestamp of the interval rendered in UTC."
    )
    index: int = Field(
        ..., ge=0, description="Zero-based index relative to start_time."
    )
    pump_commands: list[PumpCommand] = Field(
        ..., description="Commands targeting each pump id."
    )


class Decision24Response(BaseModel):
    """Response payload for the /decision24 endpoint."""

    start_time: datetime = Field(
        ..., description="Normalized UTC start time used to build the timeline."
    )
    interval_minutes: int = Field(
        default=DECISION24_INTERVAL_MINUTES,
        description="Minutes per interval (always 15).",
    )
    steps: list[Decision24Step] = Field(
        ..., description="Ordered collection of 96 steps covering 24 hours."
    )
    metadata: Decision24Metadata = Field(
        ..., description="Additional context about the generated plan."
    )
