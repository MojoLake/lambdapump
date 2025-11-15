## Backend Technical Plan – Intelligent Flow Optimization

### 1. Scope and Goals

The backend will provide a **single service** that:

- **Exposes a simple HTTP API** for:
  - Requesting a pump schedule (`POST /decision`).
  - Health checking (`GET /health`).
  - (Optional, later) Baseline-only schedule (`GET /baseline`) and simulation tooling (`POST /simulation`).
- **Implements a modular, agent-based architecture** that orchestrates:
  - `ForecastAgent`, `ElectricityPriceAgent`, `BufferManagerAgent`, `PumpSchedulerAgent`, `LLMDecisionAgent`, `SafetyAgent`.
- **Encapsulates all backend code under a `backend/` directory** at the project root.

This document defines the **initial template** and **first API** so that we can quickly get a working backend and iteratively fill in the internal logic.

---

### 2. Technology Choices

- **Language**: Python 3.13.
- **Web framework**: FastAPI.
- **Server**: Uvicorn for local dev.
- **Environment / dependencies**:
  - `pyproject.toml` using **Poetry** or **uv** (preferred) for dependency management.
  - `.env` for secrets (e.g. Google Cloud / Vertex AI credentials) managed via `python-dotenv` or FastAPI settings.
- **Data / numeric stack**:
  - `pandas`, `numpy` for data handling and simulation.
- **LLM integration (Gemini via Vertex AI)**:
  - Use Google Cloud Vertex AI (Gemini models) via the official Python client (e.g. `google-cloud-aiplatform`), configured with project ID, region, and model name.

---

### 3. Backend Directory Structure

All backend code lives under `backend/`:

- `backend/`
  - `pyproject.toml` (or `requirements.txt`) – backend dependencies.
  - `main.py` – FastAPI app entrypoint (`app` instance, includes router wiring).
  - `config.py` – settings (paths, API keys, feature flags, default horizons).
  - `api/`
    - `__init__.py`
    - `routes.py` – main HTTP routes (`/health`, `/decision`, later `/baseline`, `/simulation`).
    - `schemas.py` – Pydantic models for requests/responses.
  - `core/`
    - `simulation.py` – deterministic simulation engine (volume, L1, energy, constraints).
    - `constraints.py` – hard/soft constraint definitions and checkers.
    - `baselines.py` – simple baseline strategies for comparison.
  - `agents/`
    - `__init__.py`
    - `forecast_agent.py`
    - `electricity_price_agent.py`
    - `buffer_manager_agent.py`
    - `pump_scheduler_agent.py`
    - `llm_decision_agent.py`
    - `safety_agent.py`
  - `services/`
    - `orchestration_service.py` – glue that calls agents + simulation to produce a schedule.
    - `llm_client.py` – Gemini API wrapper (stub initially).
  - `models/`
    - `domain.py` – core domain types (Pump, TunnelState, Schedule, etc.).
  - `data_access/`
    - `__init__.py`
    - `loaders.py` – helpers to read from `data/` (Excel, PDFs, derived curves).
  - `tests/`
    - `test_health_endpoint.py`
    - `test_decision_endpoint.py`
    - `test_simulation_core.py` (later).

The **initial implementation** will scaffold these modules as lightweight placeholders where most functions return dummy values, so the API is callable end-to-end.

---

### 4. Initial API Design (Minimal Viable Backend)

#### 4.1 `GET /health`

- **Purpose**: Simple liveness check, verifies that the app is running and can access basic configuration.
- **Request**: No body.
- **Response (JSON)**:
  - `status`: `"ok"`.
  - `version`: backend version or git SHA (optional).
  - `detail`: short string, e.g. `"backend up"`.

#### 4.2 `POST /decision`

- **Purpose**: Compute a pump schedule over a short planning horizon using stub agents and a simplified simulation.
- **Input (JSON)** – simplified for the first iteration:

  - `current_time_index`: integer (e.g. 0-based index into the timeseries).
  - `current_L1`: float – current tunnel level.
  - `current_volume`: float – current tunnel volume (optional; if missing, derive from L1).
  - `pump_statuses`: list of objects:
    - `id`: string or integer.
    - `is_on`: boolean.
    - `frequency`: float (Hz or %), optional.
  - `planning_horizon_steps`: integer (e.g. 96 for 24 h @ 15 min).
  - `mode`: string – `"baseline_only"` or `"with_llm"` (initial implementation may treat both the same).

- **Output (JSON)**:
  - `schedule`: list of time steps, each containing per-pump actions:
    - `time_index`: integer.
    - `pump_commands`: list of `{ id, is_on, frequency }`.
  - `predicted_energy_cost`: float (stubbed in first iteration).
  - `baseline_energy_cost`: float (stubbed or same as predicted in first iteration).
  - `constraint_summary`:
    - `has_violations`: boolean.
    - `violations`: empty list for MVP.
  - `explanation`: human-readable string (dummy explanation for MVP, later powered by Gemini).

For the **very first version**, the orchestration can ignore real data and simply:

- Keep all pumps running at a safe default frequency.
- Return a constant schedule and zero violations.
- Provide a template explanation like: `"Using default baseline scheduling; agents not fully enabled yet."`

---

### 5. Agent and Service Responsibilities (Stub Phase)

For the initial template, agents will be **thin, deterministic stubs**:

- **`ForecastAgent`** (`agents/forecast_agent.py`):

  - Function: `forecast_inflow(current_time_index, horizon_steps) -> list[float]`.
  - MVP: returns a constant inflow based on a simple average from historical data or a fixed number.

- **`ElectricityPriceAgent`** (`agents/electricity_price_agent.py`):

  - Function: `get_price_series(current_time_index, horizon_steps) -> list[float]`.
  - MVP: returns a flat price or simple slice from a static series.

- **`BufferManagerAgent`** (`agents/buffer_manager_agent.py`):

  - Function: `plan_buffer_targets(...) -> list[dict]` with target L1 bands.
  - MVP: returns a fixed band (e.g. L1 between 1.0–2.0 m) for all steps.

- **`PumpSchedulerAgent`** (`agents/pump_scheduler_agent.py`):

  - Function: `generate_baseline_schedule(buffer_targets, state, horizon_steps)`.
  - MVP: simple rule “keep pumps on at fixed frequency unless L1 below minimum.”

- **`LLMDecisionAgent`** (`agents/llm_decision_agent.py`):

  - Function: `refine_schedule_with_llm(baseline_schedule, context)`.
  - MVP: pass-through (returns baseline unchanged) plus placeholder explanation string.

- **`SafetyAgent`** (`agents/safety_agent.py`):

  - Function: `enforce_constraints(schedule, initial_state) -> (safe_schedule, summary)`.
  - MVP: returns schedule unchanged with `has_violations = False`.

- **`OrchestrationService`** (`services/orchestration_service.py`):
  - Single function, e.g. `compute_decision(request: DecisionRequest) -> DecisionResponse`.
  - Calls all agents in sequence (even if they return stubbed data) so the pipeline is already wired.

---

### 6. Simulation Core (Phase 1 Skeleton)

For the initial API to work, the simulation core can be very simple:

- **Input**:
  - Initial state (`L1`, volume, pump states).
  - Schedule (per-pump actions per step).
  - Optional inflow and price series.
- **Output**:
  - Trajectory of L1, volume, flow F2, and energy usage.

**MVP behavior**:

- Assume a linear mapping between pump frequency and outflow `F2`.
- Update volume with a simple balance: `V_{t+1} = V_t + F1_t * dt - F2_t * dt`.
- Convert volume to L1 using a basic approximate mapping before using real tunnel curves.
- Compute energy cost with a constant specific energy or simple power–flow relationship.

The goal is not to be accurate at first, but to have a deterministic function that we can unit test and plug into the `/decision` endpoint.

---

### 7. Implementation Steps (Backend)

1. **Scaffold backend structure**

   - Create `backend/` directory and all subfolders listed in Section 3.
   - Initialize Python project (`pyproject.toml` or `requirements.txt`) with FastAPI, Uvicorn, Pydantic, and basic scientific stack.

2. **Create FastAPI app and routes**

   - Implement `main.py` with FastAPI instance and include router from `api/routes.py`.
   - Implement `GET /health` and stub `POST /decision` endpoints using `schemas.py` Pydantic models.

3. **Add orchestration and stub agents**

   - Implement `services/orchestration_service.py` and minimal agent stubs that return deterministic, simple outputs.
   - Wire `/decision` endpoint to call `compute_decision` and return its result.

4. **Introduce basic simulation core**

   - Implement `core/simulation.py` with a very simple volume/level update and cost computation.
   - Use this in `OrchestrationService` to get trajectories and a total energy cost.

5. **Testing and local run**

   - Add minimal tests for `/health` and `/decision`.
   - Provide a `make run-backend` or `uvicorn backend.main:app --reload` command in `README` for quick start.

6. **Next phases (beyond initial template)**
   - Refine agents using real data from `data/`.
   - Implement real constraint checks and SafetyAgent logic.
   - Integrate Gemini for LLMDecisionAgent and produce high-quality explanations.

---

### 8. Notes and Assumptions

- All backend logic and infrastructure live strictly inside `backend/`; the project root holds only shared assets (e.g. `data/`, `planning/`, high-level `README.md`).
- The initial API emphasizes **stability and clarity** over realism: we aim to have a callable endpoint early, then iterate on the internals.
- The design keeps **agents and simulation loosely coupled** via `services/orchestration_service.py` so components can be swapped or improved without changing the external API.
