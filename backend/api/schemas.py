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


class RainForecast(BaseModel):
    """Rain forecast data point."""

    timestamp_minutes_from_start: int = Field(
        ...,
        description="Minutes from start of forecast (0-1425 for 24h in 15min intervals)",
    )
    intensity: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Rain intensity from 0 (no rain) to 1 (heavy rain)",
    )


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
    rain_forecast: list[RainForecast] = Field(
        default=[],
        description="Optional rain forecast for the planning period (96 intervals).",
    )


class Decision24Step(BaseModel):
    """Single 15-minute interval pump statuses for the 24h plan."""

    timestamp: datetime = Field(
        ..., description="End timestamp of the interval rendered in UTC."
    )
    pumps: list[PumpStatus] = Field(..., description="Pump statuses for the interval.")


class FlowData(BaseModel):
    """Flow data for a 15-minute interval."""

    timestamp: datetime = Field(..., description="Timestamp of the interval in UTC.")
    flow: float = Field(..., description="Flow in m³/h.")


class PriceData(BaseModel):
    """Price data for a 15-minute interval."""

    timestamp: datetime = Field(..., description="Timestamp of the interval in UTC.")
    price: float = Field(..., description="Price in €/kWh.")


class Decision24Response(BaseModel):
    """Response payload for the /decision24 endpoint."""

    plan: list[Decision24Step] = Field(
        ..., description="Ordered collection of 96 steps covering 24 hours."
    )
    flow_data: list[FlowData] = Field(..., description="Flow data for the 24 hours.")
    price_data: list[PriceData] = Field(..., description="Price data for the 24 hours.")
    reasoning: str = Field(
        ..., description="AI-generated reasoning for the entire 24h plan."
    )


class OPCUAPumpStateResponse(BaseModel):
    """OPC UA pump state response."""

    pump_id: str = Field(..., description="Pump identifier")
    is_on: bool = Field(..., description="Whether the pump is on")
    frequency: float = Field(..., description="Operating frequency in Hz")
    flow_rate: float = Field(..., description="Flow rate in m³/h")
    power_consumption: float = Field(..., description="Power consumption in kW")
    runtime_hours: float = Field(..., description="Total runtime hours")
    status: str = Field(..., description="Pump status text")


class OPCUAControlRequest(BaseModel):
    """Request to control a pump via OPC UA."""

    pump_id: str = Field(..., description="Pump identifier (S1, S2, L1-L6)")
    action: Literal["start", "stop"] = Field(..., description="Control action")


class OPCUAControlResponse(BaseModel):
    """Response from OPC UA control operation."""

    success: bool = Field(..., description="Whether the operation succeeded")
    message: str = Field(..., description="Result message")
    pump_id: str = Field(..., description="Pump identifier")
