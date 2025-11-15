### Stage 3 – Sub‑Agents and Orchestrator Integration

This document describes the third implementation stage: implement the main sub‑agents (forecast, electricity price, buffer manager, pump scheduler, LLM decision, safety) as **simple deterministic components**, and wire them into the orchestration service so that `/decision` uses a full pipeline.

---

### 1. Goals and Non‑Goals

- **Goals**
  - Implement the following agents as separate modules under `backend/agents/`:
    - `ForecastAgent`
    - `ElectricityPriceAgent`
    - `BufferManagerAgent`
    - `PumpSchedulerAgent`
    - `LLMDecisionAgent`
    - `SafetyAgent`
  - Update `OrchestrationService` so `compute_decision`:
    - Calls each agent in sequence.
    - Passes only the necessary inputs between them.
    - Produces a decision response whose schedule comes from the agent pipeline.
  - Keep all agents **pure and deterministic** for now (no external IO).
  - Extend tests to cover agent behavior and the full pipeline.
- **Non‑Goals**
  - No real ML forecasting, dynamic pricing, or sophisticated buffer logic.
  - No real safety constraints beyond simple placeholders.
  - No real LLM integration; LLM calls remain stubbed.

---

### 2. Agent Responsibilities and Interfaces

All agents live under `backend/agents/` and expose clear, minimal functions.

- **`forecast_agent.py`**

  - `forecast_inflow(current_time_index: int, horizon_steps: int) -> list[float]`
  - Stage 3 behavior:
    - Return a constant inflow (e.g. `[fixed_inflow] * horizon_steps`) or a simple pattern.

- **`electricity_price_agent.py`**

  - `get_price_series(current_time_index: int, horizon_steps: int) -> list[float]`
  - Stage 3 behavior:
    - Return a flat price series (e.g. `[fixed_price] * horizon_steps`) or a simple cyclical pattern.

- **`buffer_manager_agent.py`**

  - `plan_buffer_targets(current_state, horizon_steps: int) -> list[dict]`
  - Stage 3 behavior:
    - Return a list of dicts, each containing a fixed L1 band, e.g. `{ "min_L1": 1.0, "max_L1": 2.0 }`.

- **`pump_scheduler_agent.py`**

  - `generate_baseline_schedule(buffer_targets, initial_state, horizon_steps: int)`
  - Stage 3 behavior:
    - Produce a schedule with simple rules, e.g.:
      - Keep pumps on at a fixed frequency when within band.
      - Optionally switch off pumps if `L1` would fall below `min_L1` based on a naive projection.

- **`llm_decision_agent.py`**

  - `refine_schedule_with_llm(baseline_schedule, context) -> tuple[schedule, explanation]`
  - Stage 3 behavior:
    - Pass through the `baseline_schedule` unchanged.
    - Return a static or lightly parameterized explanation string.

- **`safety_agent.py`**
  - `enforce_constraints(schedule, initial_state) -> tuple[safe_schedule, constraint_summary]`
  - Stage 3 behavior:
    - Return the schedule unchanged.
    - Set `constraint_summary.has_violations = False` and `violations = []`.

Each function should be small, explicit, and free of side effects.

---

### 3. Orchestration Flow with Agents

Update `services/orchestration_service.py` so that `compute_decision` orchestrates the full pipeline:

1. **Input interpretation**
   - Convert `DecisionRequest` into internal domain types (initial state, pump states).
2. **Forecasting and prices**
   - Call `forecast_inflow` to get inflow series.
   - Call `get_price_series` to get price series.
3. **Buffer planning**
   - Call `plan_buffer_targets` with the current state and horizon length to obtain target bands.
4. **Baseline schedule**
   - Call `generate_baseline_schedule` with buffer targets, inflow, initial state, etc., to produce a baseline schedule.
5. **LLM refinement (mode‑dependent)**
   - If `mode == "with_llm"`:
     - Call `refine_schedule_with_llm` with the baseline schedule and relevant context.
   - Otherwise:
     - Use the baseline schedule directly and a simple explanation string.
6. **Safety**
   - Call `enforce_constraints` to get the final safe schedule and constraint summary.
7. **Response construction**
   - Convert the final schedule and metadata into `DecisionResponse`.

For Stage 3, all steps are intentionally simple, but the **shape of the pipeline** should match what we expect in later, more realistic phases.

---

### 4. Interaction with Simulation Core

Once `core/simulation.py` exists (even in a basic form), update the pipeline to:

- Use the schedule and inflow series to simulate L1, volume, and energy.
- Derive `predicted_energy_cost` and `baseline_energy_cost` from the simulation outputs.

For the first iteration of Stage 3:

- It is acceptable to use a very simple simulation (e.g. constant specific energy).
- If the simulation is not yet implemented, keep the dummy cost logic from Stage 2 but ensure the orchestrator is **already structured** to plug in simulation later (e.g. a `_run_simulation` helper).

---

### 5. Testing Strategy for Stage 3

- **Agent unit tests**

  - Each agent module gets dedicated tests that verify:
    - Deterministic outputs given fixed inputs.
    - Correct horizon length and simple invariants (e.g. bands in `buffer_manager_agent`, positive prices).

- **Pipeline tests**
  - Extend `test_decision_endpoint.py` or add new tests to ensure:
    - `/decision` still works end‑to‑end.
    - The orchestrator calls into the agents and produces consistent schedules.
    - `mode == "with_llm"` returns a non‑empty explanation string from `LLMDecisionAgent`.

All tests should be fast and not depend on external resources.

---

### 6. Completion Criteria for Stage 3

Stage 3 is complete when:

- All agent modules exist with the specified functions and deterministic stub behavior.
- `compute_decision` uses the full sequence of agents to produce a schedule.
- `/decision` endpoint behavior is backed by the agent pipeline rather than hard‑coded defaults.
- Tests cover both individual agents and the integrated orchestration flow and are all passing.
