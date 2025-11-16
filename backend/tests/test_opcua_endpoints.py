"""Tests for OPC UA API endpoints."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch


@pytest.fixture
def mock_opcua_server():
    """Mock OPC UA server for testing."""
    mock_server = AsyncMock()

    # Mock pump state
    mock_server.get_pump_state = AsyncMock(
        return_value={
            "pump_id": "S1",
            "is_on": True,
            "frequency": 50.0,
            "flow_rate": 1500.0,
            "power_consumption": 190.0,
            "runtime_hours": 100.5,
            "status": "Running",
        }
    )

    # Mock update methods
    mock_server.update_pump_state = AsyncMock()

    return mock_server


@pytest.mark.asyncio
async def test_get_opcua_pump_state_success(mock_opcua_server):
    """Test getting pump state via API."""
    with patch("api.routes.get_opcua_server", return_value=mock_opcua_server):
        with patch("api.routes.OPCUA_ENABLED", True):
            from main import app

            client = TestClient(app)
            response = client.get("/opcua/pump/S1")

            assert response.status_code == 200
            data = response.json()
            assert data["pump_id"] == "S1"
            assert data["is_on"] is True
            assert data["flow_rate"] == 1500.0


@pytest.mark.asyncio
async def test_get_opcua_pump_state_not_found(mock_opcua_server):
    """Test getting state for non-existent pump."""
    mock_opcua_server.get_pump_state = AsyncMock(return_value=None)

    with patch("api.routes.get_opcua_server", return_value=mock_opcua_server):
        with patch("api.routes.OPCUA_ENABLED", True):
            from main import app

            client = TestClient(app)
            response = client.get("/opcua/pump/INVALID")

            assert response.status_code == 404


@pytest.mark.asyncio
async def test_opcua_disabled():
    """Test that endpoints return 503 when OPC UA is disabled."""
    with patch("api.routes.OPCUA_ENABLED", False):
        from main import app

        client = TestClient(app)
        response = client.get("/opcua/pump/S1")

        assert response.status_code == 503
        assert "disabled" in response.json()["detail"]


@pytest.mark.asyncio
async def test_control_pump_start(mock_opcua_server):
    """Test starting a pump via API."""
    with patch("api.routes.get_opcua_server", return_value=mock_opcua_server):
        with patch("api.routes.OPCUA_ENABLED", True):
            from main import app

            client = TestClient(app)
            response = client.post(
                "/opcua/control", json={"pump_id": "L1", "action": "start"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "started" in data["message"].lower()
            assert data["pump_id"] == "L1"

            # Verify update_pump_state was called
            mock_opcua_server.update_pump_state.assert_called_once_with(
                "L1", is_on=True
            )


@pytest.mark.asyncio
async def test_control_pump_stop(mock_opcua_server):
    """Test stopping a pump via API."""
    with patch("api.routes.get_opcua_server", return_value=mock_opcua_server):
        with patch("api.routes.OPCUA_ENABLED", True):
            from main import app

            client = TestClient(app)
            response = client.post(
                "/opcua/control", json={"pump_id": "S2", "action": "stop"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "stopped" in data["message"].lower()
            assert data["pump_id"] == "S2"

            # Verify update_pump_state was called
            mock_opcua_server.update_pump_state.assert_called_once_with(
                "S2", is_on=False
            )


@pytest.mark.asyncio
async def test_control_pump_invalid_action():
    """Test that only 'start' and 'stop' actions are accepted."""
    with patch("api.routes.OPCUA_ENABLED", True):
        from main import app

        client = TestClient(app)
        response = client.post(
            "/opcua/control", json={"pump_id": "S1", "action": "invalid"}
        )

        # Should fail validation
        assert response.status_code == 422

