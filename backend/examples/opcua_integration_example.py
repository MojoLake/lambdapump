#!/usr/bin/env python3
"""Example showing OPC UA integration with pump scheduler.

This demonstrates how to:
1. Run pump optimization
2. Update OPC UA server with scheduled states
3. Monitor the system through OPC UA

Note: This requires the OPC UA server to be running.
Run the FastAPI app first: uvicorn main:app
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.opcua_server import get_opcua_server
from services.pump_scheduler_service import (
    load_inflow_prices_from_csv,
    load_volume_level_map_from_csv,
    optimize_pump_schedule,
)
from config import FLOW_PRICE_CSV, VOLUME_LEVEL_CSV


async def update_opcua_from_schedule(schedule_result: dict, time_index: int = 0):
    """Update OPC UA server with pump schedule for a specific time interval.

    Args:
        schedule_result: Result from optimize_pump_schedule
        time_index: Time interval to use (0-95)
    """
    server = await get_opcua_server()

    print(f"\n=== Updating OPC UA at time index {time_index} ===")

    # Update system-level variables
    await server.update_system_state(
        tank_volume=float(schedule_result["volumes"][time_index]),
        tank_level=float(schedule_result["levels"][time_index]),
        total_pumped=float(schedule_result["total_pumped"]),
    )

    print(
        f"System: Volume={schedule_result['volumes'][time_index]:.1f} m³, "
        f"Level={schedule_result['levels'][time_index]:.2f} m"
    )

    # Update each pump state
    pump_states = schedule_result["pump_states"]

    for pump_id, states in pump_states.items():
        is_on = bool(states[time_index])

        # Determine flow rate and power based on pump type
        if pump_id in ["S1", "S2"]:
            flow_rate = 1500.0 if is_on else 0.0
            power = 190.0 if is_on else 0.0
        else:  # Large pumps L1-L6
            flow_rate = 3100.0 if is_on else 0.0
            power = 330.0 if is_on else 0.0

        await server.update_pump_state(
            pump_id,
            is_on=is_on,
            flow_rate=flow_rate,
            power_consumption=power,
            frequency=50.0 if is_on else 0.0,
        )

        status = "ON" if is_on else "OFF"
        print(f"  Pump {pump_id}: {status:3s} | {flow_rate:4.0f} m³/h | {power:3.0f} kW")


async def main():
    """Main integration example."""
    print("=== OPC UA Integration Example ===\n")

    # Load data
    print("Loading inflow and price data...")
    inflow, price, times = load_inflow_prices_from_csv(
        str(FLOW_PRICE_CSV), day_index=0
    )
    print(f"Loaded {len(inflow)} intervals")

    print("Loading volume-level mapping...")
    level_from_volume = load_volume_level_map_from_csv(str(VOLUME_LEVEL_CSV))

    # Optimize schedule
    print("\nRunning pump schedule optimization...")
    result = optimize_pump_schedule(
        inflow, price, level_from_volume, use_milp=False, milp_timeout=60
    )

    print(f"\nOptimization complete:")
    print(f"  Engine: {result['engine']}")
    print(f"  Total energy: {result['total_energy']:.1f} kWh")
    print(f"  Total cost: {result['total_cost']:.2f} €")
    print(f"  Constraint violations: {len(result['constraint_violations'])}")

    # Initialize OPC UA server
    print("\nInitializing OPC UA server...")
    server = await get_opcua_server()
    print("OPC UA server ready")

    # Simulate running through first few intervals
    print("\n=== Simulating First 5 Intervals ===")
    for i in range(min(5, len(inflow))):
        print(f"\n--- Interval {i} ({times[i]}) ---")
        await update_opcua_from_schedule(result, time_index=i)
        await asyncio.sleep(1)  # Wait 1 second between updates

    print("\n=== Integration Example Complete ===")
    print("\nThe OPC UA server has been updated with the schedule.")
    print("You can now connect with an OPC UA client to view the current state.")


if __name__ == "__main__":
    asyncio.run(main())

