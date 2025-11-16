"""Integration tests for the /decision24 endpoint."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from api.schemas import (
    Decision24Response,
    Decision24Step,
    PumpStatus,
)
from config import DECISION24_INTERVAL_MINUTES, DECISION24_STEP_COUNT
from main import app
from services.decision24_service import Decision24PlanError

client = TestClient(app)


def _payload() -> dict:
    return {
        "current_time": "2024-05-01T08:00:00Z",
        "weekday": "wed",
        "pumps": [
            {"id": "1.1", "is_on": False},
            {"id": "1.2", "is_on": False},
            {"id": "2.1", "is_on": False},
            {"id": "2.2", "is_on": False},
            {"id": "2.3", "is_on": False},
            {"id": "2.4", "is_on": False},
            {"id": "2.5", "is_on": False},
            {"id": "2.6", "is_on": False},
        ],
    }


def _response_payload() -> Decision24Response:
    from api.schemas import FlowData, PriceData

    pump_statuses = [
        PumpStatus(id="1.1", is_on=True, frequency=None),
        PumpStatus(id="1.2", is_on=False, frequency=None),
        PumpStatus(id="2.1", is_on=True, frequency=None),
        PumpStatus(id="2.2", is_on=False, frequency=None),
        PumpStatus(id="2.3", is_on=False, frequency=None),
        PumpStatus(id="2.4", is_on=False, frequency=None),
        PumpStatus(id="2.5", is_on=False, frequency=None),
        PumpStatus(id="2.6", is_on=False, frequency=None),
    ]

    start_time = datetime(2024, 5, 1, 8, tzinfo=timezone.utc)
    steps = [
        Decision24Step(
            timestamp=start_time
            + timedelta(minutes=DECISION24_INTERVAL_MINUTES * (i + 1)),
            pumps=pump_statuses,
        )
        for i in range(DECISION24_STEP_COUNT)
    ]

    flow_data = [
        FlowData(
            timestamp=start_time
            + timedelta(minutes=DECISION24_INTERVAL_MINUTES * (i + 1)),
            flow=1500.0 + i * 10,
        )
        for i in range(DECISION24_STEP_COUNT)
    ]

    price_data = [
        PriceData(
            timestamp=start_time
            + timedelta(minutes=DECISION24_INTERVAL_MINUTES * (i + 1)),
            price=0.05 + i * 0.001,
        )
        for i in range(DECISION24_STEP_COUNT)
    ]

    return Decision24Response(
        plan=steps,
        flow_data=flow_data,
        price_data=price_data,
        reasoning="Test optimized schedule reasoning for the entire 24-hour plan.",
    )


def test_decision24_endpoint_returns_plan(monkeypatch) -> None:
    monkeypatch.setattr("api.routes.compute_decision24", lambda _: _response_payload())

    response = client.post("/decision24", json=_payload())

    assert response.status_code == 200
    body = response.json()
    assert len(body["plan"]) == DECISION24_STEP_COUNT
    assert (
        body["reasoning"]
        == "Test optimized schedule reasoning for the entire 24-hour plan."
    )


def test_decision24_endpoint_handles_service_errors(monkeypatch) -> None:
    def _raise(_request):
        raise Decision24PlanError("optimization failed")

    monkeypatch.setattr("api.routes.compute_decision24", _raise)

    response = client.post("/decision24", json=_payload())

    assert response.status_code == 500
    assert response.json()["detail"] == "optimization failed"


def test_decision24_endpoint_accepts_pump_capacities(monkeypatch) -> None:
    captured = {}

    def _fake_service(request):
        captured["pump_capacities"] = request.pump_capacities
        return _response_payload()

    monkeypatch.setattr("api.routes.compute_decision24", _fake_service)

    payload = _payload()
    payload["pump_capacities"] = {
        "1.1": "small",
        "1.2": "small",
        "2.1": "large",
        "2.2": "large",
        "2.3": "large",
        "2.4": "large",
        "2.5": "large",
        "2.6": "large",
    }
    response = client.post("/decision24", json=payload)

    assert response.status_code == 200
    assert captured["pump_capacities"] is not None
    assert captured["pump_capacities"]["1.1"] == "small"
    assert captured["pump_capacities"]["2.1"] == "large"
