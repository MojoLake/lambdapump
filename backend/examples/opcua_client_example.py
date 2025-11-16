#!/usr/bin/env python3
"""Example OPC UA client for the LambdaPump system.

This script demonstrates how to connect to the OPC UA server and:
- Read pump states
- Write pump control commands
- Monitor system variables
- Call OPC UA methods

Usage:
    python opcua_client_example.py
"""

import asyncio
from asyncua import Client


async def main():
    """Main example demonstrating OPC UA client operations."""
    # Connect to OPC UA server
    url = "opc.tcp://localhost:4840/lambdapump/server/"
    print(f"Connecting to OPC UA server at {url}...")

    async with Client(url=url) as client:
        # Get namespace index
        nsidx = await client.get_namespace_index("http://lambdapump.example.org")
        print(f"Namespace index: {nsidx}")

        # Get root node for pump system
        pump_system = client.get_node(f"ns={nsidx};i=1")  # PumpSystem object

        print("\n=== Reading System Variables ===")

        # Read tank volume
        tank_volume_node = await pump_system.get_child(
            [f"{nsidx}:TankVolume_m3"]
        )
        tank_volume = await tank_volume_node.read_value()
        print(f"Tank Volume: {tank_volume:.1f} m³")

        # Read tank level
        tank_level_node = await pump_system.get_child([f"{nsidx}:TankLevel_m"])
        tank_level = await tank_level_node.read_value()
        print(f"Tank Level: {tank_level:.2f} m")

        # Read inflow rate
        inflow_node = await pump_system.get_child([f"{nsidx}:InflowRate_m3ph"])
        inflow_rate = await inflow_node.read_value()
        print(f"Inflow Rate: {inflow_rate:.1f} m³/h")

        print("\n=== Reading Pump States ===")

        # Read states for all pumps
        pump_ids = ["S1", "S2", "L1", "L2", "L3", "L4", "L5", "L6"]

        for pump_id in pump_ids:
            pump_obj = await pump_system.get_child([f"{nsidx}:Pump_{pump_id}"])

            is_on_node = await pump_obj.get_child([f"{nsidx}:IsOn"])
            is_on = await is_on_node.read_value()

            flow_rate_node = await pump_obj.get_child([f"{nsidx}:FlowRate_m3ph"])
            flow_rate = await flow_rate_node.read_value()

            status_node = await pump_obj.get_child([f"{nsidx}:Status"])
            status = await status_node.read_value()

            print(
                f"Pump {pump_id}: {status} | "
                f"Flow Rate: {flow_rate:.0f} m³/h | "
                f"{'ON' if is_on else 'OFF'}"
            )

        print("\n=== Writing Pump States ===")

        # Start pump S1
        pump_s1 = await pump_system.get_child([f"{nsidx}:Pump_S1"])
        is_on_node = await pump_s1.get_child([f"{nsidx}:IsOn"])
        await is_on_node.write_value(True)
        print("Started pump S1")

        # Verify it was updated
        is_on = await is_on_node.read_value()
        print(f"Pump S1 is now: {'ON' if is_on else 'OFF'}")

        # Stop pump S1
        await is_on_node.write_value(False)
        print("Stopped pump S1")

        # Verify again
        is_on = await is_on_node.read_value()
        print(f"Pump S1 is now: {'ON' if is_on else 'OFF'}")

        print("\n=== Calling OPC UA Methods ===")

        # Call StartPump method
        try:
            method_node = await pump_system.get_child([f"{nsidx}:StartPump"])
            result = await pump_system.call_method(method_node, "L1")
            print(f"StartPump('L1') result: {result}")
        except Exception as e:
            print(f"Error calling StartPump: {e}")

        # Call StopPump method
        try:
            method_node = await pump_system.get_child([f"{nsidx}:StopPump"])
            result = await pump_system.call_method(method_node, "L1")
            print(f"StopPump('L1') result: {result}")
        except Exception as e:
            print(f"Error calling StopPump: {e}")

        print("\n=== Subscribing to Changes (5 seconds) ===")

        # Subscribe to pump S1 status changes
        class SubHandler:
            """Subscription handler for OPC UA data changes."""

            def datachange_notification(self, node, val, data):
                print(f"Data change: {node} = {val}")

        handler = SubHandler()
        subscription = await client.create_subscription(100, handler)

        # Subscribe to S1 IsOn variable
        handle = await subscription.subscribe_data_change(is_on_node)
        print("Subscribed to Pump S1 IsOn changes...")

        # Toggle the pump a few times
        await asyncio.sleep(1)
        await is_on_node.write_value(True)
        await asyncio.sleep(1)
        await is_on_node.write_value(False)
        await asyncio.sleep(1)
        await is_on_node.write_value(True)
        await asyncio.sleep(1)

        # Unsubscribe
        await subscription.unsubscribe(handle)
        await subscription.delete()

        print("\n=== Example Complete ===")


if __name__ == "__main__":
    asyncio.run(main())

