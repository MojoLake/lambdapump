### Stage 1 – FastAPI Scaffold and Healthcheck

This document describes the **minimal first stage** implementation for the backend: stand up a FastAPI app with a healthcheck endpoint and the basic project structure, but no real business logic.

---

### 1. Goals and Non‑Goals

- **Goals**
  - **Expose a running FastAPI app** with a simple `GET /health` endpoint.
  - **Create the backend directory layout** described in `planning/backend_plan.md` (empty or stub modules are fine).
  - **Set up dependency management** (`pyproject.toml` with FastAPI, Uvicorn, Pydantic, basic testing stack).
  - **Add minimal automated tests** to verify `/health` works and that the app starts.
- **Non‑Goals**
  - No real simulation or scheduling.
  - No orchestration or agents beyond stubs/placeholders.
  - No external integrations (Vertex AI, data files, etc.).

---

### 2. Directory and File Structure

Create the following structure under `backend/`:

- `backend/`
  - `pyproject.toml` (or `requirements.txt`) – FastAPI, Uvicorn, Pydantic, pytest.
  - `main.py` – application entrypoint; defines `app` and includes API router.
  - `config.py` – basic settings (e.g. app name, version).
  - `api/`
    - `__init__.py`
    - `routes.py` – FastAPI router and endpoint handlers.
    - `schemas.py` – Pydantic models for the `/decision` endpoint (defined but not fully used yet).
  - `core/`
    - `__init__.py` – empty; real logic comes later.
  - `agents/`
    - `__init__.py` – empty for now.
  - `services/`
    - `__init__.py` – empty for now.
  - `models/`
    - `__init__.py` – empty for now.
  - `data_access/`
    - `__init__.py` – empty for now.
  - `tests/`
    - `test_health_endpoint.py`

This keeps the scaffold aligned with the high‑level plan, even though most modules are still empty.

---

### 3. API Design for Stage 1

- **`GET /health`**
  - **Request**: no body.
  - **Response**:
    - `status: "ok"`.
    - `version: str` – simple static version string for now (e.g. `"0.1.0"`).
    - `detail: str` – e.g. `"backend up"`.

Implementation notes:

- Define a small response model in `api/schemas.py`, e.g. `HealthResponse`.
- In `api/routes.py`, create an `APIRouter` and implement the handler `get_health()`.
- In `main.py`, create the `FastAPI` app and include the router under the root path.

---

### 4. Dependency Management

- Use **Python 3.13** (as per `backend_plan.md`).
- Use `pyproject.toml` with **uv** or **Poetry**; minimal dependencies:
  - **FastAPI**
  - **Uvicorn** (for local dev)
  - **Pydantic**
  - **pytest** and `httpx` or `pytest-asyncio` for endpoint testing

Example FastAPI‑specific configuration:

- Define an `app_name` and `version` in `config.py`.
- Optionally, read environment variables with `pydantic-settings` later (not required in Stage 1).

---

### 5. Testing Strategy for Stage 1

- **Tests to add**

  - `tests/test_health_endpoint.py`
    - Spin up the FastAPI test client on the `app` from `backend.main`.
    - Perform `GET /health` and assert:
      - HTTP status is 200.
      - JSON response contains `status == "ok"`.
      - `detail` is a non‑empty string.

- **How to run tests**
  - Use `pytest` from the `backend/` directory:
    - `cd backend`
    - `pytest`

---

### 6. Local Run Instructions

- From the project root:
  - `cd backend`
  - Run the dev server:
    - `uvicorn main:app --reload`
  - Visit `http://localhost:8000/health` and verify the JSON response.

Stage 1 is complete when:

- The FastAPI app runs locally.
- `/health` returns the expected payload.
- The test suite passes.
