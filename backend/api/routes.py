"""API routes for the backend scaffold."""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from api.schemas import (
    Decision24Request,
    Decision24Response,
    HealthResponse,
)
from config import APP_VERSION, HEALTH_DETAIL
from services.decision24_service import Decision24PlanError, compute_decision24

router = APIRouter()


@router.get(
    "/health", response_model=HealthResponse, tags=["Health"], summary="Healthcheck"
)
def get_health() -> HealthResponse:
    """Return the static health payload used for smoke tests."""
    return HealthResponse(version=APP_VERSION, detail=HEALTH_DETAIL)


@router.post(
    "/decision24",
    response_model=Decision24Response,
    tags=["Decision24"],
    summary="Compute 24 hour LLM pump plan",
)
def post_decision24(request: Decision24Request) -> Decision24Response:
    """Generate a 24 hour plan by delegating to the Decision24 service."""
    try:
        return compute_decision24(request)
    except Decision24PlanError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get(
    "/documents/TechSpec.pdf",
    tags=["Documents"],
    summary="Serve technical specification PDF",
)
def get_tech_spec_pdf():
    """Return the TechSpec.pdf document."""
    pdf_path = Path(__file__).parent.parent.parent / "TechSpec.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF not found")
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename="TechSpec.pdf",
    )
