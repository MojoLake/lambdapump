"""Tests for OPC UA server functionality."""

import pytest
from services.opcua_server import PumpOPCUAServer


@pytest.mark.asyncio
async def test_opcua_server_initialization():
    """Test OPC UA server can be initialized."""
    server = PumpOPCUAServer(
        endpoint="opc.tcp://127.0.0.1:4841/test/",
        namespace="http://test.example.org",
    )
    await server.init()

    assert server.server is not None
    assert server.idx > 0
    assert len(server.pump_nodes) == 8  # 2 small + 6 large pumps


@pytest.mark.asyncio
async def test_create_pump_objects():
    """Test pump objects are created correctly."""
    server = PumpOPCUAServer()
    await server.init()

    # Check all pumps exist
    expected_pumps = ["S1", "S2", "L1", "L2", "L3", "L4", "L5", "L6"]
    for pump_id in expected_pumps:
        assert pump_id in server.pump_nodes
        assert "is_on" in server.pump_nodes[pump_id]
        assert "frequency" in server.pump_nodes[pump_id]
        assert "flow_rate" in server.pump_nodes[pump_id]
        assert "power_consumption" in server.pump_nodes[pump_id]
        assert "status" in server.pump_nodes[pump_id]


@pytest.mark.asyncio
async def test_update_pump_state():
    """Test updating pump state variables."""
    server = PumpOPCUAServer()
    await server.init()

    # Update pump state
    await server.update_pump_state(
        "S1", is_on=True, frequency=50.0, flow_rate=1500.0, power_consumption=190.0
    )

    # Read back the state
    state = await server.get_pump_state("S1")
    assert state is not None
    assert state["is_on"] is True
    assert state["frequency"] == 50.0
    assert state["flow_rate"] == 1500.0
    assert state["power_consumption"] == 190.0
    assert state["status"] == "Running"


@pytest.mark.asyncio
async def test_update_system_state():
    """Test updating system-level state variables."""
    server = PumpOPCUAServer()
    await server.init()

    # Update system state
    await server.update_system_state(
        tank_volume=5000.0, tank_level=10.5, inflow_rate=2000.0, total_pumped=1500.0
    )

    # Read back the values
    tank_vol = await server.tank_volume_node.read_value()
    tank_lvl = await server.tank_level_node.read_value()
    inflow = await server.inflow_rate_node.read_value()
    total_pump = await server.total_pumped_node.read_value()

    assert tank_vol == 5000.0
    assert tank_lvl == 10.5
    assert inflow == 2000.0
    assert total_pump == 1500.0


@pytest.mark.asyncio
async def test_get_nonexistent_pump_state():
    """Test getting state for non-existent pump returns None."""
    server = PumpOPCUAServer()
    await server.init()

    state = await server.get_pump_state("INVALID")
    assert state is None


@pytest.mark.asyncio
async def test_update_multiple_pumps():
    """Test updating multiple pump states."""
    server = PumpOPCUAServer()
    await server.init()

    # Update multiple pumps
    pumps_to_update = [
        ("S1", True, 1500.0, 190.0),
        ("S2", False, 0.0, 0.0),
        ("L1", True, 3100.0, 330.0),
        ("L2", True, 3100.0, 330.0),
    ]

    for pump_id, is_on, flow_rate, power in pumps_to_update:
        await server.update_pump_state(
            pump_id, is_on=is_on, flow_rate=flow_rate, power_consumption=power
        )

    # Verify all states
    for pump_id, expected_on, expected_flow, expected_power in pumps_to_update:
        state = await server.get_pump_state(pump_id)
        assert state["is_on"] == expected_on
        assert state["flow_rate"] == expected_flow
        assert state["power_consumption"] == expected_power


@pytest.mark.asyncio
async def test_pump_status_follows_is_on():
    """Test that pump status text follows is_on state."""
    server = PumpOPCUAServer()
    await server.init()

    # Start pump
    await server.update_pump_state("L3", is_on=True)
    state = await server.get_pump_state("L3")
    assert state["status"] == "Running"

    # Stop pump
    await server.update_pump_state("L3", is_on=False)
    state = await server.get_pump_state("L3")
    assert state["status"] == "Stopped"


@pytest.mark.asyncio
async def test_partial_pump_state_update():
    """Test that partial updates only change specified fields."""
    server = PumpOPCUAServer()
    await server.init()

    # Initial full update
    await server.update_pump_state("L4", is_on=True, flow_rate=3100.0, frequency=50.0)

    # Partial update (only power)
    await server.update_pump_state("L4", power_consumption=350.0)

    # Verify other fields unchanged
    state = await server.get_pump_state("L4")
    assert state["is_on"] is True
    assert state["flow_rate"] == 3100.0
    assert state["frequency"] == 50.0
    assert state["power_consumption"] == 350.0

