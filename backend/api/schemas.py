"""Pydantic schemas for API responses."""
from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response payload for the healthcheck endpoint."""

    status: Literal["ok"] = Field(default="ok", description="Current service status")
    version: str = Field(..., description="Application version string")
    detail: str = Field(..., description="Additional context about service health")
