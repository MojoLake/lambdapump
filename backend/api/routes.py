"""API routes for the backend scaffold."""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from api.schemas import (
    Decision24Request,
    Decision24Response,
    HealthResponse,
    OPCUAControlRequest,
    OPCUAControlResponse,
    OPCUAPumpStateResponse,
)
from config import APP_VERSION, HEALTH_DETAIL, OPCUA_ENABLED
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


@router.get(
    "/opcua/pump/{pump_id}",
    response_model=OPCUAPumpStateResponse,
    tags=["OPC UA"],
    summary="Get pump state from OPC UA server",
)
async def get_opcua_pump_state(pump_id: str) -> OPCUAPumpStateResponse:
    """Get current pump state from the OPC UA server."""
    if not OPCUA_ENABLED:
        raise HTTPException(status_code=503, detail="OPC UA server is disabled")

    from services.opcua_server import get_opcua_server

    try:
        server = await get_opcua_server()
        state = await server.get_pump_state(pump_id)
        if state is None:
            raise HTTPException(status_code=404, detail=f"Pump {pump_id} not found")
        return OPCUAPumpStateResponse(**state)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post(
    "/opcua/control",
    response_model=OPCUAControlResponse,
    tags=["OPC UA"],
    summary="Control pump via OPC UA",
)
async def control_pump_opcua(request: OPCUAControlRequest) -> OPCUAControlResponse:
    """Control a pump via the OPC UA server."""
    if not OPCUA_ENABLED:
        raise HTTPException(status_code=503, detail="OPC UA server is disabled")

    from services.opcua_server import get_opcua_server

    try:
        server = await get_opcua_server()

        # Update pump state based on action
        if request.action == "start":
            await server.update_pump_state(request.pump_id, is_on=True)
            message = f"Pump {request.pump_id} started successfully"
        else:  # stop
            await server.update_pump_state(request.pump_id, is_on=False)
            message = f"Pump {request.pump_id} stopped successfully"

        return OPCUAControlResponse(
            success=True, message=message, pump_id=request.pump_id
        )
    except Exception as exc:
        return OPCUAControlResponse(
            success=False, message=str(exc), pump_id=request.pump_id
        )
