"""Pydantic schemas for API requests and responses."""

from datetime import datetime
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


WeekdayLiteral = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


class Decision24Request(BaseModel):
    """Request payload for the /decision24 endpoint."""

    current_time: datetime = Field(
        ..., description="Plan start timestamp provided in UTC (ISO 8601)."
    )
    weekday: WeekdayLiteral = Field(
        ..., description="Canonical weekday string used for the prompt context."
    )
    pumps: list[PumpStatus] = Field(
        ...,
        description="Ordered list of pump statuses to plan for.",
    )


class Decision24Step(BaseModel):
    """Single 15-minute interval pump statuses for the 24h plan."""

    timestamp: datetime = Field(
        ..., description="End timestamp of the interval rendered in UTC."
    )
    pumps: list[PumpStatus] = Field(..., description="Pump statuses for the interval.")
    reason: str = Field(..., description="Reason for the pump statuses.")


class Decision24Response(BaseModel):
    """Response payload for the /decision24 endpoint."""

    plan: list[Decision24Step] = Field(
        ..., description="Ordered collection of 96 steps covering 24 hours."
    )
