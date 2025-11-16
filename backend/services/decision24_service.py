"""Service responsible for the POST /decision24 endpoint."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from api.schemas import (
    Decision24Request,
    Decision24Response,
    Decision24Step,
    FlowData,
    PriceData,
    PumpStatus,
)
from config import (
    DECISION24_INTERVAL_MINUTES,
    FLOW_PRICE_CSV,
    SCHEDULER_DAY_INDEX,
    SCHEDULER_MILP_TIMEOUT,
    SCHEDULER_USE_MILP,
    VOLUME_LEVEL_CSV,
)
from services.llm_client import generate_structured_json
from services.pump_scheduler_service import (
    add_rain_to_inflow,
    load_inflow_prices_from_csv,
    load_volume_level_map_from_csv,
    optimize_pump_schedule,
)

logger = logging.getLogger(__name__)


class Decision24PlanError(RuntimeError):
    """Raised when the planning process fails."""


def compute_decision24(request: Decision24Request) -> Decision24Response:
    """Return a validated 24 hour plan powered by optimization + AI explanations."""
    logger.info(f"eliasss")
    start_time = _normalize_start_time(request.current_time)
    pumps = request.pumps
    rain_forecast = request.rain_forecast
    logger.info(f"Pumps: {pumps}")
    pump_capacities = {
        pumps[0].id: "small",
        pumps[1].id: "large",
        pumps[2].id: "large",
        pumps[3].id: "large",
        pumps[4].id: "small",
        pumps[5].id: "large",
        pumps[6].id: "large",
        pumps[7].id: "large",
    }

    logger.info(
        "Starting 24-hour planning from %s with %d pumps and %d rain forecast points",
        start_time.isoformat(),
        len(pumps),
        len(rain_forecast),
    )

    # Step 1: Load base data from CSVs
    try:
        base_inflow, prices, times = load_inflow_prices_from_csv(
            str(FLOW_PRICE_CSV), SCHEDULER_DAY_INDEX
        )
        level_from_volume = load_volume_level_map_from_csv(str(VOLUME_LEVEL_CSV))
    except Exception as e:
        logger.error(f"Failed to load base data: {e}")
        raise Decision24PlanError(f"Failed to load base data: {e}") from e

    # Step 2: Adjust inflow with rain forecast
    adjusted_inflow = add_rain_to_inflow(base_inflow, rain_forecast)

    # Step 3: Run pump scheduler optimization
    try:
        solution = optimize_pump_schedule(
            inflow=adjusted_inflow,
            price=prices,
            level_from_volume=level_from_volume,
            use_milp=SCHEDULER_USE_MILP,
            milp_timeout=SCHEDULER_MILP_TIMEOUT,
        )
    except Exception as e:
        logger.error(f"Optimization failed: {e}")
        raise Decision24PlanError(f"Optimization failed: {e}") from e

    # Step 5: Map scheduler pumps to actual pump IDs
    try:
        schedule_steps = _map_scheduler_to_decision_steps(
            scheduler_states=solution["pump_states"],
            pump_ids=[p.id for p in pumps],
            pump_capacities=pump_capacities,
            start_time=start_time,
        )
    except Exception as e:
        logger.error(f"Failed to map pump states: {e}")
        raise Decision24PlanError(f"Failed to map pump states: {e}") from e

    # Step 6: Generate AI reasoning for the entire 24h plan
    try:
        reasoning = _generate_plan_reasoning(
            schedule_steps, solution, adjusted_inflow, prices
        )
    except Exception as e:
        logger.warning(
            f"Failed to generate AI reasoning: {e}. Using default reasoning."
        )
        reasoning = (
            "Optimized 24-hour pump schedule balancing electricity costs, water volume constraints, "
            "and operational requirements. The plan minimizes energy costs while maintaining safe water levels."
        )

    logger.info(
        "Successfully completed 24-hour plan with %d steps using %s engine",
        len(schedule_steps),
        solution["engine"],
    )

    # Generate timestamps for flow and price data
    flow_data = [
        FlowData(
            timestamp=start_time
            + timedelta(minutes=DECISION24_INTERVAL_MINUTES * (t + 1)),
            flow=flow,  # * 3600,  # don't convert m³/s to m³/h
        )
        for t, flow in enumerate(adjusted_inflow)
    ]

    price_data = [
        PriceData(
            timestamp=start_time
            + timedelta(minutes=DECISION24_INTERVAL_MINUTES * (t + 1)),
            price=prices[t],
        )
        for t in range(len(prices))
    ]

    return Decision24Response(
        plan=schedule_steps,
        flow_data=flow_data,
        price_data=price_data,
        reasoning=reasoning,
    )


def _normalize_start_time(raw: datetime) -> datetime:
    """Normalize datetime to UTC timezone."""
    tz_aware = raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    return tz_aware.astimezone(timezone.utc)


def _map_scheduler_to_decision_steps(
    scheduler_states: dict[str, Any],
    pump_ids: list[str],
    pump_capacities: dict[str, str],
    start_time: datetime,
) -> list[Decision24Step]:
    """Map scheduler pump states (S1/S2/L1-L6) to actual pump IDs.

    Args:
        scheduler_states: Dict with keys S1, S2, L1-L6 mapping to binary arrays
        pump_ids: List of actual pump IDs from request
        pump_capacities: Mapping of pump ID to "small" or "large"
        start_time: Start time for the schedule

    Returns:
        List of 96 Decision24Step objects
    """
    # Separate pump IDs by capacity
    small_pump_ids = [pid for pid in pump_ids if pump_capacities.get(pid) == "small"]
    large_pump_ids = [pid for pid in pump_ids if pump_capacities.get(pid) == "large"]

    # Ensure we have the right counts
    if len(small_pump_ids) < 2:
        raise Decision24PlanError(
            f"Need at least 2 small pumps, got {len(small_pump_ids)}"
        )
    if len(large_pump_ids) < 6:
        raise Decision24PlanError(
            f"Need at least 6 large pumps, got {len(large_pump_ids)}"
        )

    # Create mapping: scheduler name -> actual ID
    pump_mapping = {
        "S1": small_pump_ids[0],
        "S2": small_pump_ids[1],
        "L1": large_pump_ids[0],
        "L2": large_pump_ids[1],
        "L3": large_pump_ids[2],
        "L4": large_pump_ids[3],
        "L5": large_pump_ids[4],
        "L6": large_pump_ids[5],
    }

    # Build Decision24Step objects
    steps = []
    for t in range(96):
        timestamp = start_time + timedelta(
            minutes=DECISION24_INTERVAL_MINUTES * (t + 1)
        )

        pump_statuses = []
        for scheduler_name, actual_id in pump_mapping.items():
            is_on = bool(scheduler_states[scheduler_name][t])
            pump_statuses.append(PumpStatus(id=actual_id, is_on=is_on, frequency=None))

        steps.append(
            Decision24Step(
                timestamp=timestamp,
                pumps=pump_statuses,
            )
        )

    return steps


def _generate_plan_reasoning(
    schedule_steps: list[Decision24Step],
    solution: dict[str, Any],
    inflow: list[float],
    prices: list[float],
) -> str:
    """Generate a comprehensive AI explanation for the entire 24-hour plan.

    Calls Vertex AI to provide human-readable reasoning for the optimized schedule.
    """
    # Build optimization summary
    summary_text = f"""Optimization Summary:
- Total Energy: {solution['total_energy']:.1f} kWh
- Total Cost: €{solution['total_cost']:.2f}
- Start Volume: {solution['start_volume']:.1f} m³
- End Volume: {solution['end_volume']:.1f} m³
- Drain Required: {solution['drain_required']}
- Drain Reached: {solution['drain_reached']}
- Constraint Violations: {', '.join(solution['constraint_violations']) if solution['constraint_violations'] else 'None'}
"""

    # Sample key intervals throughout the day
    sample_intervals = [0, 15, 31, 47, 63, 79, 95]
    intervals_summary = []
    for idx in sample_intervals:
        if idx < len(schedule_steps):
            step = schedule_steps[idx]
            pumps_on = [p.id for p in step.pumps if p.is_on]
            num_pumps = len(pumps_on)
            intervals_summary.append(
                f"  {step.timestamp.strftime('%H:%M')}: {num_pumps} pump(s) active"
            )

    # Calculate price statistics
    min_price = min(prices)
    max_price = max(prices)
    avg_price = sum(prices) / len(prices)

    # Calculate inflow statistics
    avg_inflow = sum(inflow) / len(inflow)
    max_inflow = max(inflow)

    prompt = f"""You are an expert in wastewater pump scheduling. An optimization algorithm has created a 24-hour pump schedule for a wastewater pumping station.

{summary_text}

Price Information:
- Min: €{min_price:.4f}/kWh
- Max: €{max_price:.4f}/kWh
- Avg: €{avg_price:.4f}/kWh

Inflow Information:
- Average: {avg_inflow:.1f} m³/h
- Maximum: {max_inflow:.1f} m³/h

Sample intervals from the schedule:
{chr(10).join(intervals_summary)}

Task: Provide 2-3 concise sentences explaining WHY this pumping schedule is beneficial. Focus on:
1. Key benefits achieved (e.g., cost savings, safety, efficiency)
2. Critical objectives met (e.g., maintaining safe water levels, minimizing expenses)

Be specific about the value delivered. Avoid describing HOW the algorithm works or implementation details.

Write in a clear, professional tone suitable for facility operators.
Comment specifically about one or two interesting events, where many pumps were on or off.

Respond with a JSON object containing your explanation."""

    schema = {
        "type": "object",
        "properties": {
            "reasoning": {
                "type": "string",
                "description": "Comprehensive explanation of the 24-hour pumping strategy",
            }
        },
        "required": ["reasoning"],
    }

    try:
        result = generate_structured_json(prompt=prompt, schema=schema)
        reasoning = result.payload.get("reasoning", "")

        if reasoning:
            logger.info("Successfully generated AI reasoning for 24h plan")
            return reasoning
        else:
            logger.warning("AI returned empty reasoning")
            raise ValueError("Empty reasoning returned from AI")

    except Exception as e:
        logger.error(f"AI reasoning generation failed: {e}")
        raise
