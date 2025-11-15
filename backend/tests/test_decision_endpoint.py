"""Integration tests for the /decision endpoint."""
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _payload(planning_steps: int = 3) -> dict:
    return {
        "current_time_index": 5,
        "current_L1": 3.5,
        "current_volume": 90.0,
        "pump_statuses": [
            {"id": "pump-a", "is_on": True, "frequency": 0.9},
            {"id": "pump-b", "is_on": False, "frequency": None},
        ],
        "planning_horizon_steps": planning_steps,
        "mode": "baseline_only",
    }


def test_decision_endpoint_returns_schedule_with_all_pumps() -> None:
    payload = _payload(planning_steps=5)

    response = client.post("/decision", json=payload)

    assert response.status_code == 200
    body = response.json()

    assert len(body["schedule"]) == payload["planning_horizon_steps"]
    for step in body["schedule"]:
        assert len(step["pump_commands"]) == len(payload["pump_statuses"])
    assert body["constraint_summary"]["has_violations"] is False
    assert isinstance(body["explanation"], str) and body["explanation"].strip()

