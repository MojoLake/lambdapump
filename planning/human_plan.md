## Intelligent Flow Optimization – System Plan (High Level)

### 1. Overall Goal

Design a backend service that, given current system state and forecasts, returns a **safe and cost-efficient pump schedule** over a planning horizon (e.g. 24–48 hours).  
The solution should:
- **Minimize total energy cost** (kWh × dynamic electricity price).
- **Respect strict physical and operational constraints** (L1 bounds, smooth F2, pump start/stop limits, daily emptying).
- **Expose a clean API** for a frontend and clearly explain the reasoning behind decisions.
- Be structured as a **multi-agent system** with clear responsibilities per agent.

### 2. High-Level Architecture

- **Frontend (hackathon UI)**
  - Calls the backend API to:
    - Request a new pumping decision/schedule.
    - Visualize tunnel level (L1/V), pump statuses, energy cost vs baseline.
    - Display textual explanations from the agentic AI operator.

- **Backend (Python)**
  - Implemented with a lightweight web framework (e.g. FastAPI).
  - Orchestrates multiple “agents” (Python modules/classes) that each focus on a specific subtask:
    - `ForecastAgent`
    - `ElectricityPriceAgent`
    - `BufferManagerAgent`
    - `PumpSchedulerAgent`
    - `LLMDecisionAgent`
    - `SafetyAgent`
  - Uses a **simulation core** to roll the system forward given a candidate schedule.

- **External Services**
  - **Google Gemini API** for the LLMDecisionAgent.
  - Optional: live electricity price / weather APIs (if allowed and useful), otherwise use provided time series.

### 3. Data & Simulation Core

Purpose: provide a **deterministic environment** for all agents to reason about consequences of their decisions.

- **Input data sources**
  - `Hackathon_HSY_data.xlsx` – historical 14-day data (F1, L1, V, pump flows, power, drive frequency, electricity prices).
  - Pump curves (`Pumppupienet.pdf`, `Pumppusuuret.pdf`) – mapping between pump frequency, flow, head, and efficiency.
  - Tunnel volume vs level (`Volume of tunnel vs level Blominmäki.xlsx` and `tunnel_volume_calculation.md`).

- **Simulation model**
  - State: current time index, L1 (and/or V), pump statuses (on/off, frequency), etc.
  - Transition: for each 15-minute step:
    - Use chosen pump actions → compute F2 using pump curves.
    - Update volume and L1 using mass balance and the tunnel volume formula.
    - Compute power consumption and energy cost using prices.
    - Track constraint violations (L1 bounds, runtime limits, F2 smoothness, daily emptying).

- **Baselines**
  - Implement one or two simple baseline strategies (e.g. “keep F2 roughly constant”) for comparison and for demo.

### 4. Agents and Responsibilities

#### 4.1 ForecastAgent

- **Goal:** predict near-future inflow \(F1(t)\) over the planning horizon.
- **Inputs:**
  - Recent history of F1, L1, V, and possibly labels for time-of-day/week.
  - Optionally weather/rain forecasts if accessible.
- **Outputs:**
  - Time series forecast of F1.
  - Optional derived signals (e.g. “storm risk windows”).
- **Implementation sketch:**
  - Start simple: daily pattern + moving average, or a basic ML model.
  - Keep it transparent and fast; perfect accuracy is not required for the demo.

#### 4.2 ElectricityPriceAgent

- **Goal:** provide current and future electricity prices and classify cost levels.
- **Inputs:**
  - Day-ahead price series (in Finland, known from ~14–15 o’clock for the next day).
- **Outputs:**
  - Price time series over the horizon.
  - Labels such as “cheap”, “normal”, “expensive” for time blocks.
- **Usage:**
  - Guides BufferManagerAgent and LLMDecisionAgent when to prefer pumping/storing.

#### 4.3 BufferManagerAgent

- **Goal:** define a **strategic tunnel level/volume plan** to balance risk and cost.
- **Inputs:**
  - F1 forecast from ForecastAgent.
  - Price information from ElectricityPriceAgent.
  - Current L1/V, operational constraints (L1 min/max, daily emptying requirement).
- **Outputs:**
  - Target bands for L1 or V over time, e.g.:
    - “Keep L1 between 1.0–2.0 m during cheap periods.”
    - “Lower L1 < 0.5 m between 03:00–05:00 if inflow is low.”
- **Notes:**
  - This agent is **strategic** but not the final authority; its output is a guideline for PumpSchedulerAgent and the LLMDecisionAgent.

#### 4.4 PumpSchedulerAgent

- **Goal:** convert high-level buffer targets into **feasible pump operations**.
- **Inputs:**
  - Target L1/V band from BufferManagerAgent.
  - Current state (L1, pumps) and constraints:
    - Pump capacities and efficiencies.
    - Min/max drive frequency and runtime limits.
    - Requirement for smooth F2 and no full stops in pumping.
- **Outputs:**
  - Baseline per-pump schedule over the horizon (on/off, possible speed).
- **Characteristics:**
  - Primarily algorithmic/heuristic (rule-based, greedy, or simple optimization).
  - Prioritizes feasibility and stability over perfect optimality.

#### 4.5 LLMDecisionAgent (Gemini)

- **Goal:** act as the **final strategic decision-maker**, refining the baseline schedule.
- **Inputs:**
  - Compact representation of:
    - Forecasts (F1, prices).
    - Buffer targets.
    - Baseline schedule from PumpSchedulerAgent.
    - Summary of constraints and recent violations (if any).
  - Clear instructions and a required output format (e.g. JSON schedule or deltas).
- **Outputs:**
  - An improved pump schedule, or suggested modifications to the baseline (e.g. shifts of pumping between time windows).
  - An **explanation text** that can be shown in the UI: why these decisions were taken, tradeoffs considered.
- **Role:**
  - Handles messy tradeoffs and many soft constraints.
  - Gives the system a clearly “agentic AI operator” flavor.

#### 4.6 SafetyAgent

- **Goal:** enforce **hard safety and process constraints** regardless of what other agents propose.
- **Inputs:**
  - Candidate schedule (post-LLM).
  - Simulator and constraint definitions.
- **Outputs:**
  - Either:
    - A repaired schedule that meets all hard constraints, or
    - A flag that the proposal was infeasible and needs re-planning.
- **Constraints enforced:**
  - L1 within [0, 8] m at all times.
  - No complete pumping stop for long periods.
  - Minimum run times between starts/stops.
  - Smoothness of F2 within defined tolerance.
  - Daily tunnel emptying attempt when feasible.

### 5. Backend API Design (High Level)

- **Example main endpoint**
  - `POST /decision`
  - **Request body (simplified):**
    - Current state: time, L1, pump statuses, etc.
    - Configuration: planning horizon, mode (e.g. “baseline_only” vs “with_llm”).
  - **Response body (simplified):**
    - Final pump schedule (per 15 min, per pump).
    - Predicted total energy cost vs baseline.
    - Summary of constraint adherence (no violations / repaired events).
    - Human-readable explanation from LLMDecisionAgent.

- **Support endpoints (optional)**
  - `GET /health` – health check.
  - `GET /baseline` – baseline schedule without LLM refinement (for comparison).
  - `GET /simulation` – run simulation for a provided schedule (developer/test tooling).

### 6. Development Phases

1. **Phase 1 – Data understanding & simulation**
   - Explore dataset, tunnel volume formulas, and pump curves.
   - Implement the simulation core and constraint checks.
   - Build and test a simple baseline schedule generator.

2. **Phase 2 – Agents (non-LLM)**
   - Implement ForecastAgent and ElectricityPriceAgent with simple models.
   - Implement BufferManagerAgent and PumpSchedulerAgent to produce a reasonable baseline strategy.

3. **Phase 3 – LLM integration**
   - Design prompts and output formats for LLMDecisionAgent (Gemini).
   - Integrate Gemini API and connect to the scheduling pipeline.
   - Add SafetyAgent as a final guardrail.

4. **Phase 4 – API & Frontend integration**
   - Wrap the orchestration pipeline in a backend API (FastAPI).
   - Integrate frontend to display:
     - L1/V over time.
     - Pump statuses and energy cost vs baseline.
     - The explanation from the agentic AI operator.

5. **Phase 5 – Polishing & storytelling**
   - Tune heuristics and prompts to get robust behavior.
   - Prepare visualizations and narratives for judging:
     - “How the agents talk to each other.”
     - “How much energy we saved compared to baseline.”
     - “How the AI explains its decisions.”

### 7. UX / Storytelling Notes

- Emphasize in the UI and presentation:
  - **There is an “AI operator”** overseeing the pumps: the LLMDecisionAgent.
  - The operator receives forecasts, price signals, and safety limits from other agents and then proposes a plan.
  - Every decision comes with a **human-readable explanation** that operators could review in real life.
- Show clear **before/after** comparisons:
  - Baseline vs AI-coordinated schedule.
  - Energy cost, L1 profile, and constraint adherence.

