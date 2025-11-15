"""FastAPI application entrypoint for the backend scaffold."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import logging

from api.routes import router as api_router
from config import APP_NAME, APP_VERSION

origins = [
    "http://localhost:3000",
    "https://localhost:3000",
    "http://206.189.53.159:3000",
    "https://206.189.53.159:3000",
    "http://lambdapump.cooking",
    "https://lambdapump.cooking",
]

app = FastAPI(title=APP_NAME, version=APP_VERSION)
app.include_router(api_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@app.get("/", include_in_schema=False)
def read_root() -> dict[str, str]:
    """Simple hint for navigating the API during early development."""
    logger.info("Root endpoint hit")
    return {"detail": "See /health"}
