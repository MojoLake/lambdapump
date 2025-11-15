"""FastAPI application entrypoint for the backend scaffold."""
from fastapi import FastAPI

from api.routes import router as api_router
from config import APP_NAME, APP_VERSION

app = FastAPI(title=APP_NAME, version=APP_VERSION)
app.include_router(api_router)


@app.get("/", include_in_schema=False)
def read_root() -> dict[str, str]:
    """Simple hint for navigating the API during early development."""
    return {"detail": "See /health"}
