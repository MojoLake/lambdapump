### Stage 4 – Decision24 Endpoint

This document defines the plan for introducing a dedicated `POST /decision24` endpoint that returns a 24 hour pump activation plan in 15 minute increments (96 steps). The scope is intentionally simple: all pumps start OFF, L1 is treated as empty, and we rely on deterministic heuristics rather than simulation.

---

### 1. Goals and Non-Goals

- **Goals**
  - Accept the current clock time and weekday, infer the next 24 hour horizon, and emit a schedule that lists which pumps should be ON for every 15 minute slot.
  - Keep pump states, timeline construction, and responses deterministic so downstream clients can rely on stable output while the real orchestration pipeline matures.
  - Reuse as much of the existing orchestration and schema tooling as possible to keep the codebase small and explicit.
- **Non-Goals**
  - No real inflow modelling, buffer tracking, or constraint enforcement.
  - No dependency on the LLM explanation path that `/decision` currently uses.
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
2. **Create the planning timeline**
   - Define `interval = 15 minutes`.
   - Generate 96 datetimes: `start_time + interval * i`, store alongside `index`.
   - Store both UTC values (for internal logic) and localized strings for readability.
3. **Synthesize the initial state**
   - Create `pump_states = [PumpState(id=p, is_on=False, frequency=None) for p in pump_ids]`.
   - Define `initial_L1 = 0.0` (empty) and `initial_volume = 0.0`.
   - Package these into a lightweight `Decision24State` dataclass to keep state mutation explicit.
4. **Decide pump activations**
   - Use simple, table-driven heuristics that map `(weekday_type, time_of_day_block)` to the number of pumps that should run.
   - Example weekday template (local times):
     | Block | Time range | Pumps on |
     | --- | --- | --- |
     | `night` | 00:00-05:45 | 0 |
     | `morning_charge` | 06:00-11:45 | 1 |
     | `daytime_base` | 12:00-15:45 | 2 |
     | `evening_peak` | 16:00-21:45 | 3 |
     | `late_evening` | 22:00-23:45 | 1 |
   - Weekend template can collapse to fewer pumps (e.g. max 2). Each template entry specifies:
     - `pump_count`: how many pumps to turn on.
     - `frequency`: optional constant per pump (default 0.75 when `is_on=True`).
   - For each timeline step, determine the applicable block, select the first `pump_count` pump ids in a deterministic order, set them `is_on=True`, others `False`.
5. **Assemble response**
   - Convert the 96 internal `ScheduleStep` objects into API `Decision24Step` payloads using the same `PumpCommand` schema as `/decision`.
   - Populate `metadata` with: `{"weekday": resolved_weekday, "timezone": tz, "heuristic_version": "v1", "assumptions": {"initial_pumps": "all off", "initial_L1": 0.0}}`.

---

### 4. Module and Code Changes

- **Schemas (`api/schemas.py`)**
  - Add `Decision24Request`, `Decision24Response`, and `Decision24Step`.
  - Keep new models in their own section to avoid coupling with the existing `/decision` structs.
- **Routes (`api/routes.py`)**
  - Add a new handler `post_decision24` mounted at `/decision24`.
  - Handler calls `compute_decision24(request: Decision24Request)` and returns the response.
- **Service (`services/orchestration_service.py` or new module)**
  - Option A: extend the existing module with `compute_decision24` plus private helpers `_build_24h_timeline`, `_select_pumps_for_step`, `_default_pump_ids`.
  - Option B: create `services/decision24_service.py` to keep the legacy `/decision` logic isolated. Either choice should keep functions small and pure.
  - Service stays stateless and does not call external APIs.
- **Config**
  - Introduce constants for default pump ids, default frequency, timezone string, and the heuristic tables so they are easy to tune.

---

### 5. Testing Strategy

- **Unit tests for the service**
  - Validate that exactly 96 steps are produced and that timestamps increase by 15 minutes.
  - Verify pump selection logic for boundary times (block transitions) and both weekday types.
  - Assert that defaults (all pumps off, L1=0) are reflected in the metadata.
- **API test (`tests/test_decision24_endpoint.py`)**
  - Post a minimal payload and verify status 200, step count = 96, each step contains commands for all pumps, and metadata echoes the requested weekday.
  - Additional test for optional timezone parameter (e.g. `UTC`) to ensure serialization honors the override.
- **Regression guard**
  - Snapshot a small portion of the schedule (first and last 2 steps) to ensure heuristics remain deterministic unless intentionally changed.

---

### 6. Open Questions and Follow-ups

- Should the 24 hour plan eventually reuse the agent pipeline from `/decision`, or stay as a lightweight helper? (Current plan favors isolation to keep scope tight.)
- Do we ever expect the caller to pass real-time pump states for the 24 hour plan, or is the "all off" assumption permanent?
- Should frequencies remain `null` or use a constant per pump? Documentation currently suggests `0.75` when a pump is active, but this can be tuned once we plug in simulation.
- When real inflow data arrives, the heuristic tables will likely be replaced by buffer-aware scheduling; the plan should stay modular so we can drop a smarter strategy in place.
