"""Unit tests for the decision24 service."""

from datetime import datetime, timezone

import pytest

from api.schemas import Decision24Request
from config import DECISION24_STEP_COUNT
from services import decision24_service
from services.decision24_service import Decision24PlanError, compute_decision24
from services.forecast_service import ForecastSeries
from services.llm_client import StructuredLLMResult


def _request() -> Decision24Request:
    return Decision24Request(
        current_time=datetime(2024, 5, 1, 8, tzinfo=timezone.utc),
        weekday="wed",
        timezone="UTC+02:00",
        pump_ids=["pump-a", "pump-b"],
    )


def _forecast(values: float) -> ForecastSeries:
    return ForecastSeries(values=[values] * DECISION24_STEP_COUNT, unit="unit")


def _llm_result(step_count: int = DECISION24_STEP_COUNT, pump_id: str = "pump-a"):
    steps = []
    for index in range(step_count):
        steps.append(
            {
                "index": index,
                "timestamp": "2024-05-01T08:00:00Z",
                "pump_states": [
                    {
                        "id": pump_id,
                        "is_on": index % 2 == 0,
                        "frequency": 0.8,
                    }
                ],
            }
        )
    payload = {"plan_version": "plan-v1", "steps": steps, "notes": "ok"}
    return StructuredLLMResult(
        payload=payload, prompt_token_count=12, candidate_token_count=24
    )


def test_compute_decision24_returns_valid_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    request = _request()

    monkeypatch.setattr(
        decision24_service,
        "get_l1_flow_forecast",
        lambda *args, **kwargs: _forecast(0.5),
    )
    monkeypatch.setattr(
        decision24_service,
        "get_electricity_price_forecast",
        lambda *args, **kwargs: _forecast(45.0),
    )
    monkeypatch.setattr(decision24_service, "_invoke_llm", lambda *_: _llm_result())

    response = compute_decision24(request)

    assert len(response.steps) == DECISION24_STEP_COUNT
    assert all(
        len(step.pump_commands) == len(request.pump_ids) for step in response.steps
    )
    assert response.metadata.plan_version == "plan-v1"
    assert response.metadata.token_usage is not None
    assert response.metadata.weekday == request.weekday
    assert response.metadata.flow_forecast_sample


def test_compute_decision24_rejects_unknown_pump(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = _request()

    monkeypatch.setattr(
        decision24_service,
        "get_l1_flow_forecast",
        lambda *args, **kwargs: _forecast(0.5),
    )
    monkeypatch.setattr(
        decision24_service,
        "get_electricity_price_forecast",
        lambda *args, **kwargs: _forecast(45.0),
    )
    monkeypatch.setattr(
        decision24_service, "_invoke_llm", lambda *_: _llm_result(pump_id="pump-x")
    )

    with pytest.raises(Decision24PlanError):
        compute_decision24(request)


def test_compute_decision24_rejects_incorrect_step_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = _request()

    monkeypatch.setattr(
        decision24_service,
        "get_l1_flow_forecast",
        lambda *args, **kwargs: _forecast(0.5),
    )
    monkeypatch.setattr(
        decision24_service,
        "get_electricity_price_forecast",
        lambda *args, **kwargs: _forecast(45.0),
    )
    monkeypatch.setattr(
        decision24_service, "_invoke_llm", lambda *_: _llm_result(step_count=10)
    )

    with pytest.raises(Decision24PlanError):
        compute_decision24(request)
