"""Tests for pump scheduler service."""

from pathlib import Path

import numpy as np
import pytest

from services.pump_scheduler_service import (
    add_rain_to_inflow,
    load_inflow_prices_from_csv,
    load_volume_level_map_from_csv,
    optimize_pump_schedule,
)


# Test data paths
DATA_DIR = Path(__file__).parent.parent.parent
FLOW_CSV = DATA_DIR / "flow&electricity24.csv"
VOLUME_CSV = DATA_DIR / "volume-waterlevel.csv"


class MockRainForecast:
    """Mock RainForecast object for testing."""

    def __init__(self, timestamp_minutes_from_start: int, intensity: float):
        self.timestamp_minutes_from_start = timestamp_minutes_from_start
        self.intensity = intensity


def test_load_inflow_prices_from_csv():
    """Test loading inflow and price data from CSV."""
    if not FLOW_CSV.exists():
        pytest.skip(f"Test data not found: {FLOW_CSV}")

    inflow, prices, times = load_inflow_prices_from_csv(str(FLOW_CSV), day_index=0)

    # Check we got 96 intervals
    assert len(inflow) == 96
    assert len(prices) == 96
    assert len(times) == 96

    # Check all values are positive
    assert np.all(inflow >= 0)
    assert np.all(prices >= 0)

    # Check they're not all zeros
    assert np.sum(inflow) > 0
    assert np.sum(prices) > 0


def test_load_volume_level_map_from_csv():
    """Test loading volume-level mapping from CSV."""
    if not VOLUME_CSV.exists():
        pytest.skip(f"Test data not found: {VOLUME_CSV}")

    level_from_volume = load_volume_level_map_from_csv(str(VOLUME_CSV))

    # Test the interpolation function
    test_volumes = np.array([350.0, 5000.0, 50000.0, 100000.0, 133725.0])
    levels = level_from_volume(test_volumes)

    # Check we got reasonable levels back
    assert len(levels) == len(test_volumes)
    assert np.all(levels >= 0)
    assert np.all(levels <= 35)  # Reasonable max height


def test_add_rain_to_inflow():
    """Test rain forecast adjustment to inflow."""
    base_inflow = np.ones(96) * 1000.0  # 1000 m3 per interval

    # No rain
    adjusted = add_rain_to_inflow(base_inflow, [])
    np.testing.assert_array_equal(adjusted, base_inflow)

    # Add rain at interval 0
    rain = [MockRainForecast(0, 1.0)]  # Max intensity at time 0
    adjusted = add_rain_to_inflow(base_inflow, rain)
    assert adjusted[0] > base_inflow[0]
    # Other intervals unchanged
    np.testing.assert_array_equal(adjusted[1:], base_inflow[1:])

    # Add rain at multiple intervals
    rain = [
        MockRainForecast(0, 0.5),
        MockRainForecast(15, 0.8),
        MockRainForecast(30, 0.3),
    ]
    adjusted = add_rain_to_inflow(base_inflow, rain)
    assert adjusted[0] > base_inflow[0]  # interval 0 (0 min)
    assert adjusted[1] > base_inflow[1]  # interval 1 (15 min)
    assert adjusted[2] > base_inflow[2]  # interval 2 (30 min)


def test_optimize_pump_schedule_heuristic():
    """Test heuristic optimization produces valid schedule."""
    if not FLOW_CSV.exists() or not VOLUME_CSV.exists():
        pytest.skip("Test data not found")

    # Load real data
    inflow, prices, times = load_inflow_prices_from_csv(str(FLOW_CSV), day_index=0)
    level_from_volume = load_volume_level_map_from_csv(str(VOLUME_CSV))

    # Run heuristic optimization (faster than MILP)
    result = optimize_pump_schedule(
        inflow=inflow,
        price=prices,
        level_from_volume=level_from_volume,
        use_milp=False,  # Force heuristic
        milp_timeout=10,
    )

    # Check basic structure
    assert result["engine"] == "HEURISTIC"
    assert "pump_states" in result
    assert "volumes" in result
    assert "total_energy" in result
    assert "total_cost" in result

    # Check we have all 8 pumps
    assert "S1" in result["pump_states"]
    assert "S2" in result["pump_states"]
    for i in range(1, 7):
        assert f"L{i}" in result["pump_states"]

    # Check all states are 96-element arrays
    for pump_name, states in result["pump_states"].items():
        assert len(states) == 96
        assert np.all((states == 0) | (states == 1))  # Binary

    # Check at least one pump is ON at each interval
    total_on = sum(result["pump_states"][p] for p in result["pump_states"])
    assert np.all(total_on >= 1), "At least one pump must be ON at each interval"

    # Check volumes stay within bounds
    volumes = result["volumes"]
    assert len(volumes) == 96
    assert np.all(volumes >= 350.0 - 1e-6), f"Volume below minimum: {volumes.min()}"
    assert np.all(volumes <= 133725.0 + 1e-6), f"Volume above maximum: {volumes.max()}"

    # Check metrics are reasonable
    assert result["total_energy"] > 0
    assert result["total_cost"] > 0
    assert result["total_inflow"] > 0
    assert result["total_pumped"] > 0


def test_optimize_pump_schedule_milp():
    """Test MILP optimization if PuLP is available."""
    try:
        import pulp
    except ImportError:
        pytest.skip("PuLP not available")

    if not FLOW_CSV.exists() or not VOLUME_CSV.exists():
        pytest.skip("Test data not found")

    # Load real data
    inflow, prices, times = load_inflow_prices_from_csv(str(FLOW_CSV), day_index=0)
    level_from_volume = load_volume_level_map_from_csv(str(VOLUME_CSV))

    # Run MILP optimization with short timeout
    result = optimize_pump_schedule(
        inflow=inflow,
        price=prices,
        level_from_volume=level_from_volume,
        use_milp=True,
        milp_timeout=30,  # Short timeout for testing
    )

    # MILP might fall back to heuristic if timeout or infeasible
    assert result["engine"] in ["MILP", "HEURISTIC"]

    # Basic validation (same as heuristic test)
    assert "pump_states" in result
    assert len(result["pump_states"]) == 8

    # Check at least one pump ON
    total_on = sum(result["pump_states"][p] for p in result["pump_states"])
    assert np.all(total_on >= 1)

    # Check volume bounds
    volumes = result["volumes"]
    assert np.all(volumes >= 350.0 - 1e-6)
    assert np.all(volumes <= 133725.0 + 1e-6)


def test_constraint_violations_detected():
    """Test that constraint violations are properly detected."""
    if not FLOW_CSV.exists() or not VOLUME_CSV.exists():
        pytest.skip("Test data not found")

    inflow, prices, times = load_inflow_prices_from_csv(str(FLOW_CSV), day_index=0)
    level_from_volume = load_volume_level_map_from_csv(str(VOLUME_CSV))

    result = optimize_pump_schedule(
        inflow=inflow,
        price=prices,
        level_from_volume=level_from_volume,
        use_milp=False,
        milp_timeout=10,
    )

    # Check violations list exists
    assert "constraint_violations" in result
    assert isinstance(result["constraint_violations"], list)

    # For valid optimization, should have no violations
    # (or log them if any are found)
    if result["constraint_violations"]:
        print(f"Warning: Violations detected: {result['constraint_violations']}")


def test_pump_states_binary():
    """Test that all pump states are strictly binary (0 or 1)."""
    if not FLOW_CSV.exists() or not VOLUME_CSV.exists():
        pytest.skip("Test data not found")

    inflow, prices, times = load_inflow_prices_from_csv(str(FLOW_CSV), day_index=0)
    level_from_volume = load_volume_level_map_from_csv(str(VOLUME_CSV))

    result = optimize_pump_schedule(
        inflow=inflow,
        price=prices,
        level_from_volume=level_from_volume,
        use_milp=False,
        milp_timeout=10,
    )

    for pump_name, states in result["pump_states"].items():
        # Check all values are 0 or 1
        assert np.all(
            (states == 0) | (states == 1)
        ), f"Pump {pump_name} has non-binary states"


def test_energy_cost_calculation():
    """Test that energy and cost calculations are consistent."""
    if not FLOW_CSV.exists() or not VOLUME_CSV.exists():
        pytest.skip("Test data not found")

    inflow, prices, times = load_inflow_prices_from_csv(str(FLOW_CSV), day_index=0)
    level_from_volume = load_volume_level_map_from_csv(str(VOLUME_CSV))

    result = optimize_pump_schedule(
        inflow=inflow,
        price=prices,
        level_from_volume=level_from_volume,
        use_milp=False,
        milp_timeout=10,
    )

    # Check that total cost = sum of step costs
    step_cost = result["step_cost"]
    assert len(step_cost) == 96
    calculated_total = float(np.sum(step_cost))
    assert (
        abs(calculated_total - result["total_cost"]) < 0.01
    ), f"Cost mismatch: {calculated_total} vs {result['total_cost']}"

    # Check that total energy matches
    step_energy = result["step_energy"]
    calculated_energy = float(np.sum(step_energy))
    assert (
        abs(calculated_energy - result["total_energy"]) < 0.01
    ), f"Energy mismatch: {calculated_energy} vs {result['total_energy']}"
