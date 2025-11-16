"""FastAPI application entrypoint for the backend scaffold."""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router as api_router
from config import APP_NAME, APP_VERSION, OPCUA_ENABLED, OPCUA_ENDPOINT

origins = [
    "http://localhost:3000",
    "https://localhost:3000",
    "http://206.189.53.159:3000",
    "https://206.189.53.159:3000",
    "http://lambdapump.cooking",
    "https://lambdapump.cooking",
]

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# OPC UA server task
opcua_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan: startup and shutdown."""
    global opcua_task

    # Startup
    if OPCUA_ENABLED:
        logger.info(f"Starting OPC UA server at {OPCUA_ENDPOINT}")
        from services.opcua_server import start_opcua_server

        opcua_task = asyncio.create_task(start_opcua_server(OPCUA_ENDPOINT))
        # Give it a moment to initialize
        await asyncio.sleep(0.5)
        logger.info("OPC UA server task created")
    else:
        logger.info("OPC UA server disabled")

    yield

    # Shutdown
    if opcua_task is not None:
        logger.info("Stopping OPC UA server")
        opcua_task.cancel()
        try:
            await opcua_task
        except asyncio.CancelledError:
            logger.info("OPC UA server task cancelled")


app = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)
app.include_router(api_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
def read_root() -> dict[str, str]:
    """Simple hint for navigating the API during early development."""
    logger.info("Root endpoint hit")
    return {"detail": "See /health"}
