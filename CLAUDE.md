# CLAUDE.md - Project Context

## Architecture

Multi-agent system built with Python + FastAPI.

### Agents
1. **ForecastAgent** - Predicts inflow F1(t)
2. **ElectricityPriceAgent** - Provides electricity prices and classifications
3. **BufferManagerAgent** - Defines strategic tunnel level/volume plans
4. **PumpSchedulerAgent** - Converts targets into feasible pump operations
5. **LLMDecisionAgent** (Google Gemini) - Final decision-maker with explanations
6. **SafetyAgent** - Enforces hard constraints as final guardrail

### Simulation Core
- 15-minute time steps
- Tracks L1 (level), V (volume), pump statuses, power, costs
- Validates constraints

## Key Constraints
- L1 within [0, 8] meters
- No complete pumping stop for long periods
- Minimum run times between starts/stops
- F2 smoothness requirements
- Daily tunnel emptying when feasible

## API Endpoints
- `POST /decision` - Main scheduling endpoint
- `GET /health` - Health check
- `GET /baseline` - Baseline schedule without LLM
- `GET /simulation` - Test simulation runs

## Development Guidelines

### Testing Requirements
**REQUIRED**: All new functionalities MUST include tests:
- Unit tests for agent logic
- Integration tests for agent interactions
- API endpoint tests
- Simulation validation tests
- Constraint validation tests

Use pytest.

### Code Organization
- Keep agents modular with clear interfaces
- Separate simulation core
- Thin API layer
- Document LLM prompts clearly

### Priorities
1. Safety first - never violate constraints
2. Transparency - explainable decisions
3. Feasibility over optimality
4. Clear agent separation
