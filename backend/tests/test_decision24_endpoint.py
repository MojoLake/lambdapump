"""Integration tests for the /decision24 endpoint."""
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from api.schemas import (
    Decision24Metadata,
    Decision24Response,
    Decision24Step,
    Decision24TokenUsage,
    PumpCommand,
)
from config import DECISION24_INTERVAL_MINUTES, DECISION24_STEP_COUNT
from main import app
from services.decision24_service import Decision24PlanError

client = TestClient(app)


def _payload() -> dict:
    return {
        "current_time": "2024-05-01T08:00:00Z",
        "weekday": "wed",
        "timezone": "UTC+02:00",
        "pump_ids": ["pump-a", "pump-b"],
    }


def _response_payload() -> Decision24Response:
    commands = [
        PumpCommand(id="pump-a", is_on=True, frequency=0.8),
        PumpCommand(id="pump-b", is_on=False, frequency=None),
    ]
    steps = [
        Decision24Step(
            timestamp=datetime(2024, 5, 1, 8, tzinfo=timezone.utc),
            index=index,
            pump_commands=commands,
        )
        for index in range(DECISION24_STEP_COUNT)
    ]
    metadata = Decision24Metadata(
        weekday="wed",
        timezone="UTC+02:00",
        heuristic_version="llm-v1",
        plan_version="plan-v1",
        pump_ids=["pump-a", "pump-b"],
        assumptions=["assumption-a"],
        token_usage=Decision24TokenUsage(prompt_tokens=12, completion_tokens=24),
        flow_forecast_sample=[0.1, 0.2],
        electricity_price_sample=[30.0, 31.0],
        notes="ok",
    )
    return Decision24Response(
        start_time=datetime(2024, 5, 1, 8, tzinfo=timezone.utc),
        interval_minutes=DECISION24_INTERVAL_MINUTES,
        steps=steps,
        metadata=metadata,
    )


def test_decision24_endpoint_returns_plan(monkeypatch) -> None:
    monkeypatch.setattr("api.routes.compute_decision24", lambda _: _response_payload())

    response = client.post("/decision24", json=_payload())

    assert response.status_code == 200
    body = response.json()
    assert len(body["steps"]) == DECISION24_STEP_COUNT
    assert body["metadata"]["timezone"] == "UTC+02:00"


def test_decision24_endpoint_handles_service_errors(monkeypatch) -> None:
    def _raise(_request):
        raise Decision24PlanError("llm failed")

    monkeypatch.setattr("api.routes.compute_decision24", _raise)

    response = client.post("/decision24", json=_payload())

    assert response.status_code == 500
    assert response.json()["detail"] == "llm failed"


def test_decision24_endpoint_passes_timezone_override(monkeypatch) -> None:
    captured = {}

    def _fake_service(request):
        captured["timezone"] = request.timezone
        return _response_payload()

    monkeypatch.setattr("api.routes.compute_decision24", _fake_service)

    payload = _payload()
    payload["timezone"] = "UTC"
    response = client.post("/decision24", json=payload)

    assert response.status_code == 200
    assert captured["timezone"] == "UTC"


