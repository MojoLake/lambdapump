"""OPC UA server for pump control.

Exposes pump states and control through OPC UA protocol for industrial automation.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from asyncua import Server, ua
from asyncua.common.methods import uamethod

logger = logging.getLogger(__name__)


class PumpOPCUAServer:
    """OPC UA server for pump monitoring and control."""

    def __init__(
        self,
        endpoint: str = "opc.tcp://0.0.0.0:4840/lambdapump/server/",
        namespace: str = "http://lambdapump.example.org",
    ):
        """Initialize OPC UA server.

        Args:
            endpoint: OPC UA server endpoint URL
            namespace: Namespace URI for custom nodes
        """
        self.endpoint = endpoint
        self.namespace = namespace
        self.server: Server | None = None
        self.idx: int = 0
        self.pump_nodes: dict[str, dict[str, Any]] = {}
        self.running = False

    async def init(self) -> None:
        """Initialize the OPC UA server and create address space."""
        self.server = Server()
        await self.server.init()

        # Set server properties
        self.server.set_endpoint(self.endpoint)
        self.server.set_server_name("LambdaPump OPC UA Server")

        # Setup namespace
        uri = self.namespace
        self.idx = await self.server.register_namespace(uri)

        # Create object for pump system
        objects = self.server.nodes.objects
        pump_system = await objects.add_object(self.idx, "PumpSystem")

        # Add system-level properties
        self.tank_volume_node = await pump_system.add_variable(
            self.idx, "TankVolume_m3", 0.0
        )
        await self.tank_volume_node.set_writable()

        self.tank_level_node = await pump_system.add_variable(
            self.idx, "TankLevel_m", 0.0
        )
        await self.tank_level_node.set_writable()

        self.inflow_rate_node = await pump_system.add_variable(
            self.idx, "InflowRate_m3ph", 0.0
        )
        await self.inflow_rate_node.set_writable()

        self.total_pumped_node = await pump_system.add_variable(
            self.idx, "TotalPumped_m3", 0.0
        )
        await self.total_pumped_node.set_writable()

        # Create pump objects - 2 small + 6 large
        small_pumps = ["S1", "S2"]
        large_pumps = [f"L{i+1}" for i in range(6)]
        all_pumps = small_pumps + large_pumps

        for pump_id in all_pumps:
            await self._create_pump_object(pump_system, pump_id)

        # Add control methods
        await self._add_control_methods(pump_system)

        logger.info(f"OPC UA server initialized at {self.endpoint}")

    async def _create_pump_object(
        self, parent: Any, pump_id: str
    ) -> dict[str, Any]:
        """Create OPC UA object structure for a single pump.

        Args:
            parent: Parent OPC UA node
            pump_id: Pump identifier (S1, S2, L1, etc.)

        Returns:
            Dictionary of pump node references
        """
        # Create pump object
        pump_obj = await parent.add_object(self.idx, f"Pump_{pump_id}")

        # Add variables
        is_on = await pump_obj.add_variable(self.idx, "IsOn", False)
        await is_on.set_writable()

        frequency = await pump_obj.add_variable(self.idx, "Frequency_Hz", 50.0)
        await frequency.set_writable()

        flow_rate = await pump_obj.add_variable(self.idx, "FlowRate_m3ph", 0.0)
        await flow_rate.set_writable()

        power_consumption = await pump_obj.add_variable(
            self.idx, "PowerConsumption_kW", 0.0
        )
        await power_consumption.set_writable()

        runtime_hours = await pump_obj.add_variable(
            self.idx, "RuntimeHours", 0.0
        )
        await runtime_hours.set_writable()

        status = await pump_obj.add_variable(
            self.idx, "Status", "Stopped", varianttype=ua.VariantType.String
        )
        await status.set_writable()

        # Store node references
        self.pump_nodes[pump_id] = {
            "object": pump_obj,
            "is_on": is_on,
            "frequency": frequency,
            "flow_rate": flow_rate,
            "power_consumption": power_consumption,
            "runtime_hours": runtime_hours,
            "status": status,
        }

        logger.info(f"Created OPC UA object for pump {pump_id}")
        return self.pump_nodes[pump_id]

    async def _add_control_methods(self, parent: Any) -> None:
        """Add OPC UA methods for pump control.

        Args:
            parent: Parent OPC UA node
        """

        @uamethod
        async def start_pump(parent_node, pump_id: str) -> str:
            """Start a specific pump."""
            if pump_id in self.pump_nodes:
                await self.pump_nodes[pump_id]["is_on"].write_value(True)
                await self.pump_nodes[pump_id]["status"].write_value("Running")
                logger.info(f"Started pump {pump_id} via OPC UA method")
                return f"Pump {pump_id} started successfully"
            return f"Pump {pump_id} not found"

        @uamethod
        async def stop_pump(parent_node, pump_id: str) -> str:
            """Stop a specific pump."""
            if pump_id in self.pump_nodes:
                await self.pump_nodes[pump_id]["is_on"].write_value(False)
                await self.pump_nodes[pump_id]["status"].write_value("Stopped")
                logger.info(f"Stopped pump {pump_id} via OPC UA method")
                return f"Pump {pump_id} stopped successfully"
            return f"Pump {pump_id} not found"

        @uamethod
        async def start_all_pumps(parent_node) -> str:
            """Start all pumps."""
            for pump_id in self.pump_nodes:
                await self.pump_nodes[pump_id]["is_on"].write_value(True)
                await self.pump_nodes[pump_id]["status"].write_value("Running")
            logger.info("Started all pumps via OPC UA method")
            return "All pumps started successfully"

        @uamethod
        async def stop_all_pumps(parent_node) -> str:
            """Stop all pumps."""
            for pump_id in self.pump_nodes:
                await self.pump_nodes[pump_id]["is_on"].write_value(False)
                await self.pump_nodes[pump_id]["status"].write_value("Stopped")
            logger.info("Stopped all pumps via OPC UA method")
            return "All pumps stopped successfully"

        # Add methods to the pump system object
        await parent.add_method(
            self.idx,
            "StartPump",
            start_pump,
            [ua.VariantType.String],
            [ua.VariantType.String],
        )
        await parent.add_method(
            self.idx,
            "StopPump",
            stop_pump,
            [ua.VariantType.String],
            [ua.VariantType.String],
        )
        await parent.add_method(
            self.idx, "StartAllPumps", start_all_pumps, [], [ua.VariantType.String]
        )
        await parent.add_method(
            self.idx, "StopAllPumps", stop_all_pumps, [], [ua.VariantType.String]
        )

        logger.info("Added OPC UA control methods")

    async def update_pump_state(
        self,
        pump_id: str,
        is_on: bool | None = None,
        frequency: float | None = None,
        flow_rate: float | None = None,
        power_consumption: float | None = None,
    ) -> None:
        """Update pump state variables in OPC UA address space.

        Args:
            pump_id: Pump identifier
            is_on: Pump on/off state
            frequency: Operating frequency in Hz
            flow_rate: Flow rate in m3/h
            power_consumption: Power consumption in kW
        """
        if pump_id not in self.pump_nodes:
            logger.warning(f"Pump {pump_id} not found in OPC UA server")
            return

        nodes = self.pump_nodes[pump_id]

        if is_on is not None:
            await nodes["is_on"].write_value(is_on)
            status = "Running" if is_on else "Stopped"
            await nodes["status"].write_value(status)

        if frequency is not None:
            await nodes["frequency"].write_value(frequency)

        if flow_rate is not None:
            await nodes["flow_rate"].write_value(flow_rate)

        if power_consumption is not None:
            await nodes["power_consumption"].write_value(power_consumption)

    async def update_system_state(
        self,
        tank_volume: float | None = None,
        tank_level: float | None = None,
        inflow_rate: float | None = None,
        total_pumped: float | None = None,
    ) -> None:
        """Update system-level state variables.

        Args:
            tank_volume: Tank volume in m3
            tank_level: Water level in meters
            inflow_rate: Inflow rate in m3/h
            total_pumped: Total pumped volume in m3
        """
        if tank_volume is not None:
            await self.tank_volume_node.write_value(tank_volume)

        if tank_level is not None:
            await self.tank_level_node.write_value(tank_level)

        if inflow_rate is not None:
            await self.inflow_rate_node.write_value(inflow_rate)

        if total_pumped is not None:
            await self.total_pumped_node.write_value(total_pumped)

    async def get_pump_state(self, pump_id: str) -> dict[str, Any] | None:
        """Read pump state from OPC UA address space.

        Args:
            pump_id: Pump identifier

        Returns:
            Dictionary with pump state or None if not found
        """
        if pump_id not in self.pump_nodes:
            return None

        nodes = self.pump_nodes[pump_id]
        return {
            "pump_id": pump_id,
            "is_on": await nodes["is_on"].read_value(),
            "frequency": await nodes["frequency"].read_value(),
            "flow_rate": await nodes["flow_rate"].read_value(),
            "power_consumption": await nodes["power_consumption"].read_value(),
            "runtime_hours": await nodes["runtime_hours"].read_value(),
            "status": await nodes["status"].read_value(),
        }

    async def start(self) -> None:
        """Start the OPC UA server."""
        if self.server is None:
            await self.init()

        if self.server:
            async with self.server:
                self.running = True
                logger.info(f"OPC UA server started at {self.endpoint}")
                # Keep server running
                try:
                    while self.running:
                        await asyncio.sleep(1)
                except asyncio.CancelledError:
                    logger.info("OPC UA server received cancellation")
                finally:
                    self.running = False

    async def stop(self) -> None:
        """Stop the OPC UA server."""
        self.running = False
        logger.info("OPC UA server stopping")


# Global server instance
_opcua_server: PumpOPCUAServer | None = None


async def get_opcua_server() -> PumpOPCUAServer:
    """Get or create the global OPC UA server instance.

    Returns:
        PumpOPCUAServer instance
    """
    global _opcua_server
    if _opcua_server is None:
        _opcua_server = PumpOPCUAServer()
        await _opcua_server.init()
    return _opcua_server


async def start_opcua_server(
    endpoint: str = "opc.tcp://0.0.0.0:4840/lambdapump/server/",
) -> None:
    """Start the OPC UA server as a background task.

    Args:
        endpoint: OPC UA server endpoint URL
    """
    global _opcua_server
    _opcua_server = PumpOPCUAServer(endpoint=endpoint)
    await _opcua_server.start()

