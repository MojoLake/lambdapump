### Stage 2 – Orchestration Service and `/decision` Endpoint (Stubbed)

This document describes the second implementation stage: introduce a **main orchestration service** that wires together the core data flow for the `/decision` endpoint, while still using very simple internal behavior.

---

### 1. Goals and Non‑Goals

- **Goals**
  - Implement the `POST /decision` endpoint as described in `backend_plan.md`.
  - Create a **single orchestration service** that:
    - Takes a validated request model.
    - Produces a deterministic decision response with a schedule and metadata.
  - Keep internal logic simple and mostly hard‑coded; prioritize **end‑to‑end flow** over realism.
  - Add tests that exercise `/decision` and the orchestration service.
- **Non‑Goals**
  - No real forecasting, pricing, or safety checks yet.
  - No LLM calls or external services.
  - No complex simulation; can use very basic or stubbed calculations.

---

### 2. API and Models for `/decision`

Define the request and response Pydantic models in `api/schemas.py`, aligned with the high‑level design.

- **Request: `DecisionRequest`**

  - `current_time_index: int`
  - `current_L1: float`
  - `current_volume: float | None = None`
  - `pump_statuses: list[PumpStatus]`
    - `PumpStatus`:
      - `id: str`
      - `is_on: bool`
      - `frequency: float | None = None`
  - `planning_horizon_steps: int`
  - `mode: Literal["baseline_only", "with_llm"]`

- **Response: `DecisionResponse`**
  - `schedule: list[ScheduleStep]`
    - `ScheduleStep`:
      - `time_index: int`
      - `pump_commands: list[PumpCommand]`
        - `PumpCommand`:
          - `id: str`
          - `is_on: bool`
          - `frequency: float | None`
  - `predicted_energy_cost: float`
  - `baseline_energy_cost: float`
  - `constraint_summary: ConstraintSummary`
    - `ConstraintSummary`:
      - `has_violations: bool`
      - `violations: list[str]`
  - `explanation: str`

In `api/routes.py`, add a `POST /decision` route that:

- Accepts a `DecisionRequest` body.
- Calls the orchestration service.
- Returns a `DecisionResponse`.

---

### 3. Orchestration Service Design

Create `services/orchestration_service.py` with a single main function:

- **Function**

  - `compute_decision(request: DecisionRequest) -> DecisionResponse`

- **Responsibilities in Stage 2**
  - Interpret basic initial state from the request (L1, volume, pump statuses).
  - Generate a **simple baseline schedule** over the requested horizon:
    - Keep pump statuses constant or apply a simple deterministic rule (e.g. always on at default frequency).
  - Optionally call a tiny internal helper to compute a crude energy cost (constant cost per step is fine).
  - Populate `constraint_summary` with:
    - `has_violations = False`
    - `violations = []`
  - Populate `explanation` with a static message, e.g. `"Using default baseline scheduling; agents not fully enabled yet."`

Implementation notes:

- To keep responsibilities clear, `compute_decision` should **not** directly know about FastAPI; it only receives Pydantic models and returns Pydantic models.
- Internal helper functions can live in the same module for now (e.g. `_generate_default_schedule`, `_compute_dummy_cost`).

---

### 4. Minimal Domain Models

To avoid circular dependencies, define domain‑level types in `models/domain.py` that roughly mirror the Pydantic models but are not tied to FastAPI:

- `PumpState`, `ScheduleStep`, `Schedule`, and a simple `ConstraintSummary`.

Stage 2 can keep these models very thin:

- They mainly provide type safety and clarity inside `services/orchestration_service.py`.
- Conversions between Pydantic models and domain models can be simple `from_request` / `to_response` helpers or direct transformations.

---

### 5. Testing Strategy for Stage 2

- **Endpoint tests**

  - Add `tests/test_decision_endpoint.py`:
    - Use FastAPI test client.
    - Create a minimal valid `DecisionRequest` payload.
    - Call `POST /decision`.
    - Assert:
      - Status code is 200.
      - `schedule` length equals `planning_horizon_steps`.
      - Each `ScheduleStep` has `pump_commands` for all input pumps.
      - `constraint_summary.has_violations` is `False`.
      - `explanation` is non‑empty.

- **Service tests**
  - Add unit tests for `compute_decision`:
    - Directly instantiate a `DecisionRequest`.
    - Call `compute_decision`.
    - Assert basic invariants (e.g. stable pump IDs, constant frequency rule, horizon length).

Run all tests from `backend/` with `pytest`.

---

### 6. Completion Criteria for Stage 2

Stage 2 is complete when:

- `POST /decision` is implemented and callable from a client.
- The orchestration service produces a deterministic, non‑empty schedule and metadata.
- Endpoint and service tests pass.
- The implementation remains simple and explicit, ready to be refactored when real agents and simulation are introduced in Stage 3.
