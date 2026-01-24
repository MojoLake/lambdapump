# λPump

🥉 **3rd place — Junction 2025 (Valmet x HSY challenge)**

**Multi-agent AI for autonomous wastewater pump scheduling** — built in 48 hours at Junction 2025.

## What it does

λPump transforms Helsinki's wastewater infrastructure into a self-optimizing system. It forecasts inflow, tracks electricity spot prices, and schedules 8 pumps across a 24-hour horizon to minimize energy costs while respecting hard safety constraints.

The system solves a Mixed Integer Linear Program (MILP) to find globally optimal pump schedules, with a heuristic fallback for robustness. An LLM layer provides human-readable explanations for every decision. It makes the "black box" of a numerical algorithm transparent to facility operators.

## Tech stack

- **Backend**: FastAPI + PuLP (MILP solver) + Google Gemini for decision explanations
- **Frontend**: Next.js with a reactive simulation UI
- **Protocol**: OPC UA integration for industrial-grade communication
- **Optimization**: 96-interval (15-min resolution) scheduling with min-runtime constraints, volume bounds, and mandatory drain targets

## Key features

- Real-time pump scheduling that adapts to rain forecasts and price signals
- Constraint-safe optimization (volume ∈ [350, 133,725] m³, at least 1 pump always ON)
- Interactive simulation with adjustable rain intensity
- AI-generated reasoning for every 24h plan

## Run locally

```bash
# Backend
cd backend && uv sync && uv run uvicorn main:app --reload

# Frontend
cd frontend && npm install && npm run dev
```

## The challenge

> *"Build a multi-agent AI that autonomously minimizes wastewater pumping energy by forecasting inflow, power prices, and flow dynamics in real time."*
>
> — Valmet x HSY, Junction 2025

---

Built with sleep deprivation and relentless will.
