"""Placeholder forecast providers used by the decision24 service.

These helpers currently return deterministic data so the service can be
exercised and unit-tested. They can be replaced with real integrations once
the upstream data sources are ready without changing the service contract.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List


@dataclass(frozen=True)
class ForecastSeries:
    """Simple container for forecast values and their units."""

    values: List[float]
    unit: str


def get_l1_flow_forecast(
    start_time: datetime, steps: int, interval_minutes: int
) -> ForecastSeries:
    """Return the forecasted inflow to L1 for the next 24 hours."""
    del start_time, interval_minutes  # Placeholder args until real data is wired.
    return ForecastSeries(values=[0.0] * steps, unit="m^3/s")


def get_electricity_price_forecast(
    start_time: datetime, steps: int, interval_minutes: int
) -> ForecastSeries:
    """Return the forecasted electricity price for the next 24 hours."""
    del start_time, interval_minutes  # Placeholder args until real data is wired.
    return ForecastSeries(values=[0.0] * steps, unit="EUR/MWh")


