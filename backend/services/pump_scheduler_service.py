"""Pump scheduling optimization service.

Ports the core optimization logic from pump_scheduler.py for backend integration.
Supports both MILP (via PuLP if available) and heuristic fallback scheduling.
"""

from __future__ import annotations

import logging
import math
from typing import Any, Callable, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# -----------------------------
# Constants
# -----------------------------
T = 96
STEP_HOURS = 0.25

# Tank
MIN_VOL = 350.0
MAX_VOL = 133725.0

# Pumps
SMALL_COUNT = 2
LARGE_COUNT = 6
SMALL_RATE_H = 1500.0  # m3/h
LARGE_RATE_H = 3100.0  # m3/h
SMALL_STEP_VOL = SMALL_RATE_H * STEP_HOURS  # 375 m3 per 15 min
LARGE_STEP_VOL = LARGE_RATE_H * STEP_HOURS  # 775 m3 per 15 min
SMALL_POWER = 190.0  # kW
LARGE_POWER = 330.0  # kW
SMALL_STEP_E = SMALL_POWER * STEP_HOURS  # 47.5 kWh
LARGE_STEP_E = LARGE_POWER * STEP_HOURS  # 82.5 kWh

MIN_UP = 8
MIN_DOWN = 8

# Drain rule
DRAIN_TARGET = 375.0
INFLOW_WAIVER = 100000.0


# -----------------------------
# CSV Utilities
# -----------------------------
def read_csv_robust(path: str) -> pd.DataFrame:
    """Read CSV with automatic encoding and delimiter detection."""
    last_err = None
    for enc in (
        "utf-8",
        "utf-8-sig",
        "cp1252",
        "latin1",
        "utf-16",
        "utf-16le",
        "utf-16be",
    ):
        for sep in (";", ","):
            try:
                df = pd.read_csv(path, encoding=enc, sep=sep)
                # Drop completely empty columns/rows
                df = df.dropna(how="all")
                df = df.dropna(axis=1, how="all")
                # If we only got 1 column, the delimiter is probably wrong
                if len(df.columns) == 1:
                    continue
                # Clean column names (remove trailing semicolons/whitespace)
                df.columns = df.columns.str.strip().str.rstrip(";")
                # Clean values: strip whitespace and trailing semicolons
                for col in df.columns:
                    if df[col].dtype == "object":
                        df[col] = df[col].astype(str).str.strip().str.rstrip(";")
                # Handle European decimal format: replace comma with period
                if sep == ";":
                    for col in df.columns:
                        if df[col].dtype == "object":
                            sample = df[col].dropna().astype(str).head(10)
                            if len(sample) > 0:
                                has_european_format = False
                                for val in sample:
                                    val_str = str(val).strip()
                                    if "," in val_str:
                                        test_val = (
                                            val_str.replace(",", "")
                                            .replace("-", "")
                                            .replace("+", "")
                                        )
                                        if (
                                            test_val.replace(".", "")
                                            .replace("e", "")
                                            .replace("E", "")
                                            .isdigit()
                                        ):
                                            has_european_format = True
                                            break
                                if has_european_format:
                                    df[col] = (
                                        df[col]
                                        .astype(str)
                                        .str.replace(",", ".", regex=False)
                                    )
                return df
            except Exception as e:
                last_err = e
    raise RuntimeError(f"Failed to read CSV {path}: {last_err}")


def detect_column(df: pd.DataFrame, candidates: list[str]) -> Optional[str]:
    """Find the first column matching any of the candidate substrings."""
    for c in df.columns:
        lc = str(c).strip().lower()
        for cand in candidates:
            if cand in lc:
                return c
    return None


# -----------------------------
# Data Loading Functions
# -----------------------------
def load_inflow_prices_from_csv(
    csv_path: str, day_index: int = 0
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Load inflow and electricity price data from CSV.

    Args:
        csv_path: Path to CSV file with inflow and price columns
        day_index: Which 24h block to extract (0-based)

    Returns:
        Tuple of (inflow, prices, times) each with 96 elements
    """
    df = read_csv_robust(csv_path)

    # Identify columns
    time_col = detect_column(df, ["time", "timestamp", "stamp", "date"])
    inflow_col = detect_column(df, ["inflow", "flow", "m3/15", "m3"])
    price_col = detect_column(df, ["price", "eur/kwh", "€/kwh", "euro", "eur"])

    if inflow_col is None or price_col is None:
        raise ValueError(
            f"Could not find inflow/price columns in {csv_path}. "
            f"Columns: {list(df.columns)}"
        )

    # Keep non-null rows
    df = df.dropna(subset=[inflow_col, price_col]).reset_index(drop=True)

    # Slice the chosen 24h block
    if len(df) < (day_index + 1) * T:
        if len(df) >= T and day_index == 0:
            block = df.iloc[:T].copy()
        else:
            raise ValueError(
                f"Requested day index {day_index} requires {(day_index + 1) * T} rows, "
                f"but file has only {len(df)} valid rows."
            )
    else:
        block = df.iloc[day_index * T : (day_index + 1) * T].copy()

    # Extract series
    inflow = block[inflow_col].astype(float).to_numpy()
    price = block[price_col].astype(float).to_numpy()

    if time_col:
        times = block[time_col].astype(str).tolist()
    else:
        times = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 15, 30, 45)]

    if len(inflow) != T or len(price) != T:
        raise ValueError(
            f"Expected 96 rows for 24h @15-min; got inflow={len(inflow)}, price={len(price)}"
        )

    logger.info(
        f"Loaded inflow and prices from {csv_path}: day_index={day_index}, "
        f"total_inflow={inflow.sum():.1f} m3"
    )
    return inflow, price, times


def load_volume_level_map_from_csv(csv_path: str) -> Callable[[np.ndarray], np.ndarray]:
    """Load volume↔water level mapping and return interpolation function.

    Args:
        csv_path: Path to CSV with volume and level columns

    Returns:
        Function that converts volume array to water level array
    """
    df = read_csv_robust(csv_path)
    vol_col = detect_column(df, ["volume", "v (m", "m^3"])
    lvl_col = detect_column(df, ["level", "l (m", "height"])

    if vol_col is None or lvl_col is None:
        raise ValueError(
            f"Could not find volume/level columns in {csv_path}. "
            f"Columns: {list(df.columns)}"
        )

    m = df[[vol_col, lvl_col]].dropna().copy()
    m.columns = ["volume_m3", "level_m"]
    m = m.drop_duplicates(subset="volume_m3").sort_values("volume_m3")
    vol_knots = m["volume_m3"].to_numpy(dtype=float)
    lvl_knots = m["level_m"].to_numpy(dtype=float)

    def level_from_volume(vol_array: np.ndarray) -> np.ndarray:
        v = np.asarray(vol_array, dtype=float)
        return np.interp(
            v, vol_knots, lvl_knots, left=lvl_knots[0], right=lvl_knots[-1]
        )

    logger.info(
        f"Loaded volume-level mapping from {csv_path}: {len(vol_knots)} data points"
    )
    return level_from_volume


def add_rain_to_inflow(base_inflow: np.ndarray, rain_forecast: list[Any]) -> np.ndarray:
    """Adjust base inflow by adding rain forecast contributions.

    Args:
        base_inflow: Base inflow for 96 intervals (m3/15min)
        rain_forecast: List of RainForecast objects with timestamp_minutes_from_start and intensity

    Returns:
        Adjusted inflow array with rain contributions added
    """
    adjusted = base_inflow.copy()

    if not rain_forecast:
        return adjusted

    # Convert rain intensity to inflow contribution
    # Assuming intensity 1.0 = heavy rain adds some percentage to base inflow
    # This is a simple heuristic - adjust multiplier as needed
    # RAIN_MULTIPLIER = 0.5  # intensity 1.0 adds 50% to base inflow
    RAIN_MULTIPLIER = 10.0  # intensity 1.0 adds 100% to base inflow

    for forecast_point in rain_forecast:
        # Get interval index from timestamp
        interval_idx = forecast_point.timestamp_minutes_from_start // 15
        if 0 <= interval_idx < T:
            rain_contribution = (
                base_inflow[interval_idx] * forecast_point.intensity * RAIN_MULTIPLIER
            )
            adjusted[interval_idx] += rain_contribution

    total_rain_added = float((adjusted - base_inflow).sum())
    logger.info(
        f"Added rain forecast: total additional inflow = {total_rain_added:.1f} m3"
    )
    return adjusted


# -----------------------------
# MILP Optimizer
# -----------------------------
def try_milp(
    inflow: np.ndarray,
    price: np.ndarray,
    level_from_volume: Callable[[np.ndarray], np.ndarray],
    drain_required: bool,
    time_limit: int = 60,
) -> tuple[Optional[dict[str, Any]], str]:
    """Attempt MILP optimization using PuLP.

    Args:
        inflow: Inflow for 96 intervals (m3)
        price: Electricity price for 96 intervals (€/kWh)
        level_from_volume: Function to convert volume to water level
        drain_required: Whether drain target must be reached
        time_limit: Solver time limit in seconds

    Returns:
        Tuple of (solution_dict, status_message)
        solution_dict is None if MILP failed or unavailable
    """
    try:
        import pulp
    except Exception as e:
        return None, f"PuLP not available: {e}"

    pumps_small = [f"S{i+1}" for i in range(SMALL_COUNT)]
    pumps_large = [f"L{i+1}" for i in range(LARGE_COUNT)]
    all_pumps = pumps_small + pumps_large

    prob = pulp.LpProblem("WastewaterPumpScheduling", pulp.LpMinimize)

    # Binary on/off, starts, stops
    u = pulp.LpVariable.dicts("u", (all_pumps, range(T)), 0, 1, cat="Binary")
    y = pulp.LpVariable.dicts("start", (all_pumps, range(T)), 0, 1, cat="Binary")
    z = pulp.LpVariable.dicts("stop", (all_pumps, range(T)), 0, 1, cat="Binary")

    # Volumes and flows
    V = pulp.LpVariable.dicts(
        "V", range(T), lowBound=MIN_VOL, upBound=MAX_VOL, cat="Continuous"
    )
    Q = pulp.LpVariable.dicts(
        "Q",
        range(T),
        lowBound=0,
        upBound=SMALL_COUNT * SMALL_STEP_VOL + LARGE_COUNT * LARGE_STEP_VOL,
        cat="Continuous",
    )

    # Cyclic slack
    s_plus = pulp.LpVariable("cyc_plus", lowBound=0, cat="Continuous")
    s_minus = pulp.LpVariable("cyc_minus", lowBound=0, cat="Continuous")

    # Drain requirement
    if drain_required:
        d = pulp.LpVariable.dicts(
            "drain_hit", range(T), lowBound=0, upBound=1, cat="Binary"
        )
    else:
        d = None

    def idx_wrap(t):
        return t % T

    # Linking & min up/down (circular day)
    for p in all_pumps:
        for t in range(T):
            t_prev = idx_wrap(t - 1)
            # start/stop detection
            prob += y[p][t] >= u[p][t] - u[p][t_prev]
            prob += y[p][t] <= u[p][t]
            prob += y[p][t] <= 1 - u[p][t_prev]
            prob += z[p][t] >= u[p][t_prev] - u[p][t]
            prob += z[p][t] <= u[p][t_prev]
            prob += z[p][t] <= 1 - u[p][t]
        for t in range(T):
            # min up
            prob += (
                pulp.lpSum(u[p][idx_wrap(t + k)] for k in range(MIN_UP))
                >= MIN_UP * y[p][t]
            )
            # min down
            prob += (
                pulp.lpSum(1 - u[p][idx_wrap(t + k)] for k in range(MIN_DOWN))
                >= MIN_DOWN * z[p][t]
            )

    # At least one pump ON each step
    for t in range(T):
        prob += pulp.lpSum(u[p][t] for p in all_pumps) >= 1

    # Define pumped volume per step
    for t in range(T):
        prob += Q[t] == (
            SMALL_STEP_VOL * pulp.lpSum(u[p][t] for p in pumps_small)
            + LARGE_STEP_VOL * pulp.lpSum(u[p][t] for p in pumps_large)
        )

    # Volume balance
    for t in range(T - 1):
        prob += V[t + 1] == V[t] + inflow[t] - Q[t]
    # Wrap with slack for cyclicity
    prob += V[0] == V[T - 1] + inflow[T - 1] - Q[T - 1] + s_plus - s_minus

    # Drain target
    if d is not None:
        BIG_M = MAX_VOL - MIN_VOL
        for t in range(T):
            prob += V[t] <= DRAIN_TARGET + BIG_M * (1 - d[t])
        prob += pulp.lpSum(d[t] for t in range(T)) >= 1

    # Objective: minimize energy cost + large penalty on cyclic slack
    total_cost_terms = []
    for t in range(T):
        small_on = pulp.lpSum(u[p][t] for p in pumps_small)
        large_on = pulp.lpSum(u[p][t] for p in pumps_large)
        step_energy = SMALL_STEP_E * small_on + LARGE_STEP_E * large_on
        total_cost_terms.append(price[t] * step_energy)

    PENALTY = 1e6
    prob += pulp.lpSum(total_cost_terms) + PENALTY * (s_plus + s_minus)

    # Solve
    try:
        solver = pulp.PULP_CBC_CMD(msg=1, timeLimit=time_limit)
        logger.info("Starting MILP solver...")
        status = prob.solve(solver)
        status_text = pulp.LpStatus.get(status, str(status))
        logger.info(f"MILP solver finished with status: {status_text}")
    except Exception as e:
        return None, f"PuLP solver error: {e}"

    if not status_text.lower().startswith("optimal"):
        return None, f"PuLP status: {status_text}"

    # Extract solution
    U = {
        p: np.array([int(pulp.value(u[p][t])) for t in range(T)], dtype=int)
        for p in all_pumps
    }
    V_sol = np.array([float(pulp.value(V[t])) for t in range(T)])
    Q_sol = np.array([float(pulp.value(Q[t])) for t in range(T)])
    s_val = float(pulp.value(s_plus) - pulp.value(s_minus))

    # Build schedule arrays
    small_on_counts = sum(U[p] for p in pumps_small)
    large_on_counts = sum(U[p] for p in pumps_large)
    step_energy = SMALL_STEP_E * small_on_counts + LARGE_STEP_E * large_on_counts

    # Compute head
    levels = level_from_volume(V_sol)
    eff_head = 30.0 - levels

    result = {
        "engine": "MILP",
        "status": status_text,
        "U": U,
        "V": V_sol,
        "Q": Q_sol,
        "levels": levels,
        "eff_head": eff_head,
        "step_energy": step_energy,
        "cyc_slack": s_val,
    }
    return result, status_text


# -----------------------------
# Heuristic Optimizer
# -----------------------------
def heuristic_schedule(
    inflow: np.ndarray,
    price: np.ndarray,
    level_from_volume: Callable[[np.ndarray], np.ndarray],
    use_s2_block: bool = True,
) -> dict[str, Any]:
    """Construct a feasible schedule using heuristic placement.

    Strategy:
    - S1 ON all day (satisfies >=1 pump ON rule)
    - Optionally place one 8-step block for S2
    - Place 6 contiguous blocks for large pumps in cheapest feasible windows
    - Use prefix-buffer constraint to enforce volume >= MIN_VOL

    Args:
        inflow: Inflow for 96 intervals (m3)
        price: Electricity price for 96 intervals (€/kWh)
        level_from_volume: Function to convert volume to water level
        use_s2_block: Whether to consider using S2

    Returns:
        Dictionary with pump states and metrics
    """
    # Base always-on small pump S1
    S1 = np.ones(T, dtype=int)
    # Prefix buffer relative to lower bound
    buffer = np.cumsum(inflow - SMALL_STEP_VOL) + (DRAIN_TARGET - MIN_VOL)

    # Decide total extra pumping target
    target_extra = float(np.sum(inflow) - T * SMALL_STEP_VOL)

    # Choose near-cyclic totals
    best_combo = None
    combos = []

    # Option 1: S2 off, pick large units near target
    nL_only = int(round(target_extra / LARGE_STEP_VOL))
    for nL in (
        max(0, nL_only - 2),
        max(0, nL_only - 1),
        nL_only,
        nL_only + 1,
        nL_only + 2,
    ):
        combos.append(("S2_off", 0, nL))

    # Option 2: one S2 block (8 steps)
    if use_s2_block:
        s2_units = 8
        rem = target_extra - s2_units * SMALL_STEP_VOL
        nL_only = int(round(rem / LARGE_STEP_VOL))
        for nL in (
            max(0, nL_only - 2),
            max(0, nL_only - 1),
            nL_only,
            nL_only + 1,
            nL_only + 2,
        ):
            combos.append(("S2_on", s2_units, nL))

    # Evaluate combos
    def combo_score(tag, s2_units, nL_units):
        pumped_extra = s2_units * SMALL_STEP_VOL + nL_units * LARGE_STEP_VOL
        mismatch = abs(pumped_extra - target_extra)
        proxy_cost = s2_units * (SMALL_STEP_E / SMALL_STEP_VOL) + nL_units * (
            LARGE_STEP_E / LARGE_STEP_VOL
        )
        feasible_total = pumped_extra <= (buffer[-1] + 1e-6) + (
            SMALL_STEP_VOL if tag == "S2_off" else 0.0
        )
        return (not feasible_total, mismatch, proxy_cost)

    combos_sorted = sorted(combos, key=lambda x: combo_score(*x))

    # Choose first feasible combo
    chosen = None
    for tag, s2_units, nL_units in combos_sorted:
        pumped_extra = s2_units * SMALL_STEP_VOL + nL_units * LARGE_STEP_VOL
        if pumped_extra <= buffer[-1] + 1e-6:
            chosen = (tag, s2_units, nL_units)
            break
    if chosen is None:
        # Fall back to max feasible
        nL_units = int(math.floor(buffer[-1] / LARGE_STEP_VOL))
        chosen = ("S2_off", 0, nL_units)

    tag, s2_units, nL_units = chosen

    # Split nL_units into 6 contiguous blocks
    base_len = nL_units // LARGE_COUNT
    rem = nL_units % LARGE_COUNT
    lengths = [
        max(MIN_UP, base_len + (1 if i < rem else 0)) for i in range(LARGE_COUNT)
    ]

    # Adjust down if overshoots
    while sum(lengths) > nL_units:
        idx = np.argmax(lengths)
        if lengths[idx] > MIN_UP:
            lengths[idx] -= 1
        else:
            break

    # Place blocks in cheapest feasible windows
    nL_per_step = np.zeros(T, dtype=int)
    s2_per_step = np.zeros(T, dtype=int)
    pumped_extra_prefix = np.zeros(T)
    large_blocks = []
    small_blocks = []

    def can_place(add_vec: np.ndarray) -> bool:
        new_prefix = pumped_extra_prefix + np.cumsum(add_vec)
        return np.all(new_prefix <= buffer + 1e-6)

    def place_one_block(
        length: int, vol_per_step: float, energy_per_step: float
    ) -> Optional[int]:
        best_start = None
        best_cost = float("inf")
        for s in range(0, T - length + 1):
            add = np.zeros(T)
            add[s : s + length] += vol_per_step
            if can_place(add):
                cost = float(price[s : s + length].sum()) * energy_per_step
                if cost < best_cost:
                    best_cost, best_start = cost, s
        if best_start is not None:
            add = np.zeros(T)
            add[best_start : best_start + length] += vol_per_step
            pumped_extra_prefix[:] = pumped_extra_prefix + np.cumsum(add)
        return best_start

    # Place large pump blocks
    for L_len in sorted(lengths, reverse=True):
        s = place_one_block(L_len, LARGE_STEP_VOL, LARGE_STEP_E)
        if s is None:
            if L_len > MIN_UP:
                s = place_one_block(MIN_UP, LARGE_STEP_VOL, LARGE_STEP_E)
                if s is not None:
                    L_len = MIN_UP
            if s is None:
                continue
        nL_per_step[s : s + L_len] += 1
        large_blocks.append((s, L_len))

    # Place S2 block if requested
    if tag == "S2_on" and s2_units >= MIN_UP:
        s = place_one_block(MIN_UP, SMALL_STEP_VOL, SMALL_STEP_E)
        if s is not None:
            s2_per_step[s : s + MIN_UP] = 1
            small_blocks.append((s, MIN_UP))

    # Build per-pump arrays
    S2_arr = s2_per_step.astype(int)
    S1_arr = np.ones(T, dtype=int)
    Lpumps = []
    for s, L_len in large_blocks:
        arr = np.zeros(T, dtype=int)
        arr[s : s + L_len] = 1
        Lpumps.append(arr)
    # Pad with zeros
    while len(Lpumps) < LARGE_COUNT:
        Lpumps.append(np.zeros(T, dtype=int))

    # Volumes & head trajectory
    V = np.zeros(T, dtype=float)
    V[0] = DRAIN_TARGET
    pumped = np.zeros(T, dtype=float)
    for t in range(T):
        small_on = S1_arr[t] + S2_arr[t]
        large_on = nL_per_step[t]
        pumped[t] = small_on * SMALL_STEP_VOL + large_on * LARGE_STEP_VOL
        if t < T - 1:
            V[t + 1] = V[t] + inflow[t] - pumped[t]

    levels = level_from_volume(V)
    eff_head = 30.0 - levels

    result = {
        "engine": "HEURISTIC",
        "S1": S1_arr,
        "S2": S2_arr,
        "L_blocks": large_blocks,
        "S2_blocks": small_blocks,
        "L_individual": Lpumps,
        "nL_per_step": nL_per_step,
        "V": V,
        "pumped": pumped,
        "levels": levels,
        "eff_head": eff_head,
    }
    return result


# -----------------------------
# Main Optimization Entry Point
# -----------------------------
def optimize_pump_schedule(
    inflow: np.ndarray,
    price: np.ndarray,
    level_from_volume: Callable[[np.ndarray], np.ndarray],
    use_milp: bool = True,
    milp_timeout: int = 60,
) -> dict[str, Any]:
    """Optimize pump schedule for 24h period.

    Args:
        inflow: Inflow for 96 intervals (m3/15min)
        price: Electricity price for 96 intervals (€/kWh)
        level_from_volume: Function to convert volume to water level
        use_milp: Whether to attempt MILP optimization first
        milp_timeout: MILP solver timeout in seconds

    Returns:
        Dictionary containing:
        - engine: "MILP" or "HEURISTIC"
        - pump_states: dict mapping pump names to binary arrays
        - volumes: volume trajectory
        - levels: water level trajectory
        - metrics: energy, cost, constraint violations
    """
    total_inflow = float(inflow.sum())
    drain_required = total_inflow <= INFLOW_WAIVER

    logger.info(
        f"Starting pump schedule optimization: total_inflow={total_inflow:.1f} m3, "
        f"drain_required={drain_required}, use_milp={use_milp}"
    )

    solution = None
    note = None

    if use_milp:
        solution, note = try_milp(
            inflow, price, level_from_volume, drain_required, milp_timeout
        )
        if solution is None:
            logger.warning(f"MILP failed: {note}. Falling back to heuristic.")

    if solution is None:
        solution = heuristic_schedule(
            inflow, price, level_from_volume, use_s2_block=True
        )

    # Standardize output format
    if solution["engine"] == "MILP":
        U = solution["U"]
        pump_states = {
            "S1": U["S1"],
            "S2": U["S2"] if "S2" in U else np.zeros(T, dtype=int),
            **{f"L{i+1}": U[f"L{i+1}"] for i in range(LARGE_COUNT)},
        }
        volumes = solution["V"]
        pumped = solution["Q"]
    else:  # HEURISTIC
        pump_states = {
            "S1": solution["S1"],
            "S2": solution["S2"],
            **{f"L{i+1}": solution["L_individual"][i] for i in range(LARGE_COUNT)},
        }
        volumes = solution["V"]
        pumped = solution["pumped"]

    # Compute metrics
    small_on = pump_states["S1"] + pump_states["S2"]
    large_on = sum(pump_states[f"L{i+1}"] for i in range(LARGE_COUNT))
    step_energy = SMALL_STEP_E * small_on + LARGE_STEP_E * large_on
    step_cost = step_energy * price

    # Check constraints
    violations = []
    if np.any((small_on + large_on) < 1):
        violations.append("At least one pump ON violated")
    if np.any(volumes < MIN_VOL - 1e-6) or np.any(volumes > MAX_VOL + 1e-6):
        violations.append("Volume bounds violated")
    if drain_required and not np.any(volumes <= DRAIN_TARGET + 1e-6):
        violations.append("Drain target not reached")

    result = {
        "engine": solution["engine"],
        "pump_states": pump_states,
        "volumes": volumes,
        "pumped": pumped,
        "levels": solution["levels"],
        "effective_head": solution["eff_head"],
        "step_energy": step_energy,
        "step_cost": step_cost,
        "total_inflow": total_inflow,
        "total_pumped": float(pumped.sum()),
        "total_energy": float(step_energy.sum()),
        "total_cost": float(step_cost.sum()),
        "start_volume": float(volumes[0]),
        "end_volume": float(volumes[-1] + inflow[-1] - pumped[-1]),
        "min_volume": float(volumes.min()),
        "max_volume": float(volumes.max()),
        "drain_required": drain_required,
        "drain_reached": (
            bool(np.any(volumes <= DRAIN_TARGET + 1e-6)) if drain_required else True
        ),
        "constraint_violations": violations,
    }

    logger.info(
        f"Optimization complete: engine={result['engine']}, "
        f"total_energy={result['total_energy']:.1f} kWh, "
        f"total_cost={result['total_cost']:.2f} €, "
        f"violations={len(violations)}"
    )

    return result
