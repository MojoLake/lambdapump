"""Tests for the /health endpoint."""
from fastapi.testclient import TestClient

from config import APP_VERSION, HEALTH_DETAIL
from main import app

client = TestClient(app)


def test_health_endpoint_returns_expected_payload() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == "ok"
    assert payload["version"] == APP_VERSION
    assert payload["detail"] == HEALTH_DETAIL
    assert payload["detail"].strip()
