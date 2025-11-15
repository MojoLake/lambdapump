### Stage 4 – Decision24 Endpoint

This document defines the plan for introducing a dedicated `POST /decision24` endpoint that returns a 24 hour pump activation plan in 15 minute increments (96 steps). The scope is intentionally simple: all pumps start OFF, L1 is treated as empty, and the plan is produced by a single LLM call that returns structured pump decisions.

---

### 1. Goals and Non-Goals

- **Goals**
  - Accept the current clock time and weekday, infer the next 24 hour horizon, and emit a schedule that lists which pumps should be ON for every 15 minute slot.
  - Delegate the scheduling logic to an LLM prompt that returns a structured JSON plan; the backend focuses on context building, validation, and formatting.
  - Reuse as much of the existing orchestration and schema tooling as possible to keep the codebase small and explicit.
- **Non-Goals**
  - No real inflow modelling, buffer tracking, or constraint enforcement beyond lightweight validation of the LLM output.
  - No local heuristic engine: if the LLM call fails we simply surface an error (fallback heuristics can arrive later).
  - No attempt to back-propagate the 24 hour plan into the shorter `/decision` endpoint yet (that will be evaluated later).

---

### 2. API Contract (`POST /decision24`)

#### 2.1 Request model (`Decision24Request`)

| Field          | Type                                                  | Required | Notes                                                                                                                   |
| -------------- | ----------------------------------------------------- | -------- | ----------------------------------------------------------------------------------------------------------------------- |
| `current_time` | ISO 8601 string                                       | yes      | Timestamp representing the start of the plan in UTC.                                                                    |
| `weekday`      | Literal `["mon","tue","wed","thu","fri","sat","sun"]` | yes      | Redundant with `current_time` but supplied so callers can override weekday-specific patterns when simulating scenarios. |
| `timezone`     | Olson string                                          | no       | Defaults to `Europe/Helsinki`. Controls how timestamps are rendered in the response.                                    |
| `pump_ids`     | list[str]                                             | no       | Defaults to `["pump-a","pump-b","pump-c"]`. All pumps are assumed OFF at `current_time`.                                |

The server ignores any pump status fields because the requirement explicitly states that all pumps are initially OFF.

#### 2.2 Response model (`Decision24Response`)

| Field              | Type                   | Notes                                                                                                                      |
| ------------------ | ---------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `start_time`       | ISO 8601 string        | Echoes the normalized plan start in UTC.                                                                                   |
| `interval_minutes` | int                    | Always 15.                                                                                                                 |
| `steps`            | list[`Decision24Step`] | Contains 96 entries (24 \* 4).                                                                                             |
| `metadata`         | object                 | Houses derived facts such as weekday, timezone, heuristics version, and the default assumptions (all pumps off, L1 empty). |

`Decision24Step`:

| Field           | Type                | Notes                                                                         |
| --------------- | ------------------- | ----------------------------------------------------------------------------- |
| `timestamp`     | ISO 8601 string     | End time of the interval.                                                     |
| `index`         | int                 | 0 based offset relative to `start_time`.                                      |
| `pump_commands` | list[`PumpCommand`] | Same structure as the existing schema, but frequency may stay `null` for now. |

---

### 3. Internal Flow

1. **Normalize input**
   - Parse `current_time` into a timezone-aware `datetime`.
   - Determine the canonical weekday string (prefer the explicit `weekday` field, fallback to the parsed datetime).
   - Build the 96-step UTC timeline (`start_time + 15m * i`) to keep indices deterministic regardless of the LLM output.
2. **Prepare LLM context**
   - Create a concise prompt template that includes:
     - The normalized start time, weekday, timezone, and a shared assumption block (`all pumps off`, `L1 empty`).
     - The list of pump ids and the required number of steps (96).
     - A compact table describing operational preferences (e.g. avoid overusing pumps overnight).
   - Supply a JSON schema (using the Vertex/Gemini structured output feature) that mirrors `Decision24Step` so the model must emit valid JSON.
3. **Call LLM**
   - Invoke `GENAI_CLIENT` with the template + schema.
   - Capture the raw JSON result plus the model’s token usage for metadata.
4. **Validate and reconcile**
   - Parse the returned steps; ensure exactly 96 entries, strictly ascending timestamps, and all command ids belong to the provided pump list.
   - Clamp or default missing fields (`frequency` allowed to be null). If validation fails, raise a 5xx error with enough context for debugging.
   - Merge the model-provided timestamps with the precomputed timeline if necessary (timeline is source of truth).
5. **Assemble response**
   - Convert validated steps into API `Decision24Step` payloads using the same `PumpCommand` schema as `/decision`.
   - Populate `metadata` with items such as weekday, timezone, `heuristic_version = "llm-v1"`, token usage, and the default assumptions.

---

### 4. LLM Structured Output Contract

- **Schema**
  - `plan_version: str`
  - `steps: list[LLMPlanStep]` (96 items)
  - `notes: str` (optional free-form text for debugging)
- **LLMPlanStep**
  - `index: int`
  - `timestamp: str` (ISO 8601, UTC)
  - `pump_states: list[{ "id": str, "is_on": bool, "frequency": float | null }]`
- The backend will map `LLMPlanStep` → `Decision24Step` by reusing our `PumpCommand` model.
- Prompt instructions emphasize:
  - Hard limit of 3 pumps (or provided `pump_ids` length) per step.
  - Start from all pumps off.
  - Use no more than 2 pumps overnight (guidance, not hard constraint).
  - Always generate exactly 96 steps.

---

### 5. Module and Code Changes

- **Schemas (`api/schemas.py`)**
  - Add `Decision24Request`, `Decision24Response`, and `Decision24Step`.
  - Keep new models in their own section to avoid coupling with the existing `/decision` structs.
- **Routes (`api/routes.py`)**
  - Add a new handler `post_decision24` mounted at `/decision24`.
  - Handler calls `compute_decision24(request: Decision24Request)` and returns the response.
- **Service layer**
  - Create `services/decision24_service.py` (or extend `orchestration_service.py`) with:
    - `_build_timeline`, `_build_llm_prompt`, `_call_llm`, `_validate_llm_plan`, `_to_response_steps`.
  - The service is stateless except for the `GENAI_CLIENT`.
- **Config**
  - Introduce constants for default pump ids, timezone, prompt template id, schema definition, and max retries/timeouts for the LLM call.
- **LLM client**
  - If needed, add a thin wrapper in `services/llm_client.py` for structured-output calls so both `/decision` and `/decision24` share consistent error handling.

---

### 6. Testing Strategy

- **Service tests (LLM mocked)**
  - Patch the LLM client to return a canned structured payload; assert the service produces 96 steps and preserves metadata.
  - Add negative tests where the mock omits steps or uses unknown pump ids; ensure validation errors are raised.
- **API test (`tests/test_decision24_endpoint.py`)**
  - Post a minimal payload with the LLM mock in place and verify status 200, step count = 96, each step contains commands for all pumps, and metadata echoes the requested weekday.
  - Additional test for optional timezone parameter (e.g. `UTC`) to ensure serialization honors the override.
- **Prompt regression guard**
  - Keep fixture snapshots (first and last 2 steps) so changes in the prompt or schema are deliberate and reviewed.

---

### 7. Open Questions and Follow-ups

- Should we implement a lightweight deterministic fallback if the LLM call fails, or is surfacing an error acceptable for Stage 4?
- Do we eventually merge the `/decision` explanation LLM call with this new planning call, or keep two separate prompt templates?
- How strict should validation be around energy usage constraints before the simulation core is online?
- When real inflow data arrives, the LLM prompt can incorporate those signals; the plan should stay modular so we can pass richer context without changing the API surface.
