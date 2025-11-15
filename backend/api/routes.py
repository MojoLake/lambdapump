"""API routes for the backend scaffold."""
from fastapi import APIRouter

from api.schemas import DecisionRequest, DecisionResponse, HealthResponse
from config import APP_VERSION, HEALTH_DETAIL
from services.orchestration_service import compute_decision

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Health"], summary="Healthcheck")
def get_health() -> HealthResponse:
    """Return the static health payload used for smoke tests."""
    return HealthResponse(version=APP_VERSION, detail=HEALTH_DETAIL)


@router.post(
    "/decision",
    response_model=DecisionResponse,
    tags=["Decision"],
    summary="Compute deterministic schedule",
)
def post_decision(request: DecisionRequest) -> DecisionResponse:
    """Return a stubbed schedule by delegating to the orchestration service."""
    return compute_decision(request)
