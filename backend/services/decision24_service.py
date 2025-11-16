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

    # Step 6: Add AI explanations to the schedule
    try:
        schedule_steps = _add_ai_explanations(schedule_steps, solution)
    except Exception as e:
        logger.warning(f"Failed to add AI explanations: {e}. Using default reasons.")
        # Fall back to generic reasons
        for step in schedule_steps:
            if not step.reason:
                step.reason = (
                    "Optimized schedule based on electricity prices and constraints"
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
            flow=flow,  # * 3600,  # don't convert m³/s to m³/h for now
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
                reason="this is reasoning by elias",  # Will be filled by AI
            )
        )

    return steps


def _add_ai_explanations(
    schedule_steps: list[Decision24Step], solution: dict[str, Any]
) -> list[Decision24Step]:
    """Add AI-generated explanations to each interval in the schedule.

    Calls Vertex AI to provide human-readable reasoning for the optimized schedule.
    """
    # Build a summary of the schedule for context
    summary_text = f"""Optimization Summary:
- Engine: {solution['engine']}
- Total Energy: {solution['total_energy']:.1f} kWh
- Total Cost: €{solution['total_cost']:.2f}
- Start Volume: {solution['start_volume']:.1f} m³
- End Volume: {solution['end_volume']:.1f} m³
- Drain Required: {solution['drain_required']}
- Drain Reached: {solution['drain_reached']}
- Constraint Violations: {', '.join(solution['constraint_violations']) if solution['constraint_violations'] else 'None'}
"""

    # Sample a few intervals to explain (explaining all 96 would be too expensive)
    # Select intervals at key points: start, mid, end, and a few transition points
    intervals_to_explain = [0, 15, 31, 47, 63, 79, 95]

    # Build prompt for AI
    intervals_summary = []
    for idx in intervals_to_explain:
        step = schedule_steps[idx]
        pumps_on = [p.id for p in step.pumps if p.is_on]
        intervals_summary.append(
            f"Interval {idx} ({step.timestamp.strftime('%H:%M')}): Pumps ON: {', '.join(pumps_on)}"
        )

    prompt = f"""You are an expert in wastewater pump scheduling. An optimization algorithm has created a 24-hour pump schedule.

{summary_text}

Here are some key intervals from the schedule:
{chr(10).join(intervals_summary)}

Task: Provide brief, clear explanations (1-2 sentences) for each of these intervals explaining why these specific pumps are running.
Consider factors like:
- Electricity pricing (cheaper at night)
- Volume management (avoiding overflow/underflow)
- Operational constraints (minimum on/off times)
- Energy efficiency

Respond with a JSON object mapping interval indices to explanations."""

    schema = {
        "type": "object",
        "properties": {
            "explanations": {
                "type": "object",
                "description": "Mapping of interval index to explanation text",
                "additionalProperties": {"type": "string"},
            }
        },
        "required": ["explanations"],
    }

    try:
        result = generate_structured_json(prompt=prompt, schema=schema)
        explanations = result.payload.get("explanations", {})

        # Apply explanations to the specific intervals
        for idx_str, explanation in explanations.items():
            idx = int(idx_str)
            if 0 <= idx < len(schedule_steps):
                schedule_steps[idx].reason = explanation

        # Fill in other intervals with a generic pattern-based explanation
        for i, step in enumerate(schedule_steps):
            if not step.reason:
                # Use the closest explained interval's reasoning
                closest_idx = min(intervals_to_explain, key=lambda x: abs(x - i))
                closest_explanation = schedule_steps[closest_idx].reason
                if closest_explanation:
                    step.reason = closest_explanation
                else:
                    step.reason = "Optimized schedule balancing cost, volume constraints, and operational requirements"

    except Exception as e:
        logger.error(f"AI explanation generation failed: {e}")
        # Fill with default generic reasons
        for step in schedule_steps:
            step.reason = "Optimized schedule based on electricity prices and operational constraints"

    return schedule_steps
