"""API routes for the backend scaffold."""
from fastapi import APIRouter

from api.schemas import HealthResponse
from config import APP_VERSION, HEALTH_DETAIL

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Health"], summary="Healthcheck")
def get_health() -> HealthResponse:
    """Return the static health payload used for smoke tests."""
    return HealthResponse(version=APP_VERSION, detail=HEALTH_DETAIL)
