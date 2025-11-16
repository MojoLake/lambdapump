
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wastewater pump scheduling optimizer (24h, 15-min resolution).

- Loads inflow (m³/15min) and electricity price (€/kWh) from CSV.
- Loads tank volume↔water level mapping from CSV.
- Produces a 96-row schedule satisfying:
  * Tank safe volume bounds: [350, 133,725] m³
  * At least one pump ON every interval
  * Per-pump min ON = 2h (8 steps) and min OFF = 2h (8 steps), circular day
  * Daily drain target: reach 375 m³ at least once (unless daily inflow > 100,000 m³)
  * Start volume chosen automatically; exact start=end is enforced if feasible at 15-min granularity.
    If it is mathematically impossible (because sum inflows is not a multiple of 25 m³),
    the optimizer minimizes mismatch and reports it explicitly.

Two solution engines:
1) MILP with PuLP (if available) and a small "cyclicity slack" in the balance constraint,
   which is minimized with a large penalty in the objective.
2) A robust heuristic fallback that:
   - keeps S1 ON all day to satisfy the ">=1 pump ON" rule cheaply,
   - places one contiguous block for each large pump and (optionally) an 8-step S2 block
     in the cheapest feasible windows using a "prefix buffer" to avoid underflow,
   - honors all min on/off times and the drain target,
   - produces a near-cyclic solution when exact cyclicity is impossible.

Outputs (CSV files):
- <outdir>/pump_schedule_24h.csv  (96 rows, all required columns)
- <outdir>/pump_schedule_summary.csv

How to run:
  python3 pump_scheduler.py --flow "flow&electricity24.csv" \
                           --map "volume-waterlevel.csv" \
                           --day 0
"""
import argparse
import sys
import os
import math
from typing import Tuple, Optional, List, Dict

import numpy as np
import pandas as pd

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
SMALL_RATE_H = 1500.0           # m3/h
LARGE_RATE_H = 3100.0           # m3/h
SMALL_STEP_VOL = SMALL_RATE_H * STEP_HOURS   # 375 m3 per 15 min
LARGE_STEP_VOL = LARGE_RATE_H * STEP_HOURS   # 775 m3 per 15 min
SMALL_POWER = 190.0             # kW
LARGE_POWER = 330.0             # kW
SMALL_STEP_E = SMALL_POWER * STEP_HOURS      # 47.5 kWh
LARGE_STEP_E = LARGE_POWER * STEP_HOURS      # 82.5 kWh

MIN_UP = 8
MIN_DOWN = 8

# Drain rule
DRAIN_TARGET = 375.0
INFLOW_WAIVER = 100000.0

# -----------------------------
# Utilities
# -----------------------------
def read_csv_robust(path: str) -> pd.DataFrame:
    last_err = None
    for enc in ("utf-8", "utf-8-sig", "cp1252", "latin1", "utf-16", "utf-16le", "utf-16be"):
        for sep in (";", ","):
            try:
                df = pd.read_csv(path, encoding=enc, sep=sep)
                # Drop completely empty columns/rows
                df = df.dropna(how="all")
                df = df.dropna(axis=1, how="all")
                # If we only got 1 column, the delimiter is probably wrong - skip this attempt
                if len(df.columns) == 1:
                    continue
                # Clean column names (remove trailing semicolons/whitespace)
                df.columns = df.columns.str.strip().str.rstrip(";")
                # Clean values: strip whitespace and trailing semicolons
                for col in df.columns:
                    if df[col].dtype == 'object':
                        df[col] = df[col].astype(str).str.strip().str.rstrip(";")
                # Handle European decimal format: replace comma with period in numeric columns
                # Only do this if delimiter is semicolon (European format)
                # If delimiter is comma, commas are delimiters, not decimal separators
                if sep == ";":
                    for col in df.columns:
                        if df[col].dtype == 'object':
                            # Check if values look like European decimal numbers (contain comma as decimal)
                            sample = df[col].dropna().astype(str).head(10)
                            if len(sample) > 0:
                                # Check if any sample value contains a comma and looks numeric
                                has_european_format = False
                                for val in sample:
                                    val_str = str(val).strip()
                                    if ',' in val_str:
                                        # Remove comma and check if remaining is numeric
                                        test_val = val_str.replace(',', '').replace('-', '').replace('+', '')
                                        # Check if it's a number (allows for scientific notation)
                                        if test_val.replace('.', '').replace('e', '').replace('E', '').isdigit():
                                            has_european_format = True
                                            break
                                if has_european_format:
                                    # Replace comma with period for decimal separator
                                    df[col] = df[col].astype(str).str.replace(',', '.', regex=False)
                return df
            except Exception as e:
                last_err = e
    raise RuntimeError(f"Failed to read CSV {path}: {last_err}")

def detect_column(df: pd.DataFrame, candidates: List[str]) -> Optional[str]:
    for c in df.columns:
        lc = str(c).strip().lower()
        for cand in candidates:
            if cand in lc:
                return c
    return None

def load_flow_price(flow_csv: str, day_index: int) -> Tuple[pd.DataFrame, np.ndarray, np.ndarray, List[str]]:
    df = read_csv_robust(flow_csv)
    # Identify columns
    time_col = detect_column(df, ["time", "timestamp", "stamp", "date"])
    inflow_col = detect_column(df, ["inflow", "flow", "m3/15", "m3"])
    price_col = detect_column(df, ["price", "eur/kwh", "€/kwh", "euro", "eur"])
    if inflow_col is None or price_col is None:
        raise ValueError(f"Could not find inflow/price columns in {flow_csv}. Columns: {list(df.columns)}")

    # Keep non-null rows
    df = df.dropna(subset=[inflow_col, price_col]).reset_index(drop=True)

    # Slice the chosen 24h block
    if len(df) < (day_index + 1) * T:
        if len(df) >= T and day_index == 0:
            block = df.iloc[:T].copy()
        else:
            raise ValueError(f"Requested day index {day_index} requires {(day_index + 1) * T} rows, "
                             f"but file has only {len(df)} valid rows.")
    else:
        block = df.iloc[day_index * T:(day_index + 1) * T].copy()

    # Extract series
    inflow = block[inflow_col].astype(float).to_numpy()
    price = block[price_col].astype(float).to_numpy()
    if time_col:
        times = block[time_col].astype(str).tolist()
    else:
        times = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 15, 30, 45)]
    if len(inflow) != T or len(price) != T:
        raise ValueError(f"Expected 96 rows for 24h @15-min; got inflow={len(inflow)}, price={len(price)}")
    return block, inflow, price, times

def load_vol_level_map(map_csv: str):
    df = read_csv_robust(map_csv)
    vol_col = detect_column(df, ["volume", "v (m", "m^3"])
    lvl_col = detect_column(df, ["level", "l (m", "height"])
    if vol_col is None or lvl_col is None:
        raise ValueError(f"Could not find volume/level columns in {map_csv}. Columns: {list(df.columns)}")
    m = df[[vol_col, lvl_col]].dropna().copy()
    m.columns = ["volume_m3", "level_m"]
    m = m.drop_duplicates(subset="volume_m3").sort_values("volume_m3")
    vol_knots = m["volume_m3"].to_numpy(dtype=float)
    lvl_knots = m["level_m"].to_numpy(dtype=float)

    def level_from_volume(vol_array: np.ndarray) -> np.ndarray:
        v = np.asarray(vol_array, dtype=float)
        return np.interp(v, vol_knots, lvl_knots, left=lvl_knots[0], right=lvl_knots[-1])

    return level_from_volume

# -----------------------------
# MILP engine (optional)
# -----------------------------
def try_milp(inflow: np.ndarray, price: np.ndarray, level_from_volume, drain_required: bool, time_limit: int = 60):
    """
    Attempt a MILP with PuLP. Uses baseline fixed-power model for objective.
    Adds nonnegative slack variables s_plus/s_minus on the cyclic equality and penalizes them strongly.
    Returns None if PuLP not available or the solver status isn't optimal; otherwise returns a dict.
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
    z = pulp.LpVariable.dicts("stop",  (all_pumps, range(T)), 0, 1, cat="Binary")

    # Volumes and flows
    V = pulp.LpVariable.dicts("V", range(T), lowBound=MIN_VOL, upBound=MAX_VOL, cat="Continuous")
    Q = pulp.LpVariable.dicts("Q", range(T), lowBound=0, upBound=SMALL_COUNT*SMALL_STEP_VOL + LARGE_COUNT*LARGE_STEP_VOL, cat="Continuous")

    # Cyclic slack (to handle infeasible exact equality due to 25 m³ quanta)
    s_plus  = pulp.LpVariable("cyc_plus",  lowBound=0, cat="Continuous")
    s_minus = pulp.LpVariable("cyc_minus", lowBound=0, cat="Continuous")

    # Optional drain requirement
    if drain_required:
        d = pulp.LpVariable.dicts("drain_hit", range(T), lowBound=0, upBound=1, cat="Binary")
    else:
        d = None

    def idx_wrap(t): return t % T

    # Linking & min up/down (circular day)
    for p in all_pumps:
        for t in range(T):
            t_prev = idx_wrap(t-1)
            # start/stop detection
            prob += y[p][t] >= u[p][t] - u[p][t_prev]
            prob += y[p][t] <= u[p][t]
            prob += y[p][t] <= 1 - u[p][t_prev]
            prob += z[p][t] >= u[p][t_prev] - u[p][t]
            prob += z[p][t] <= u[p][t_prev]
            prob += z[p][t] <= 1 - u[p][t]
        for t in range(T):
            # min up: Sum of u over next MIN_UP >= MIN_UP * start[t]
            prob += pulp.lpSum(u[p][idx_wrap(t+k)] for k in range(MIN_UP)) >= MIN_UP * y[p][t]
            # min down: Sum of (1-u) over next MIN_DOWN >= MIN_DOWN * stop[t]
            prob += pulp.lpSum(1 - u[p][idx_wrap(t+k)] for k in range(MIN_DOWN)) >= MIN_DOWN * z[p][t]

    # At least one pump ON each step
    for t in range(T):
        prob += pulp.lpSum(u[p][t] for p in all_pumps) >= 1

    # Define pumped volume per step from pump states
    for t in range(T):
        prob += Q[t] == SMALL_STEP_VOL * pulp.lpSum(u[p][t] for p in pumps_small) + \
                         LARGE_STEP_VOL * pulp.lpSum(u[p][t] for p in pumps_large)

    # Volume balance across the day
    for t in range(T-1):
        prob += V[t+1] == V[t] + inflow[t] - Q[t]
    # wrap with slack for cyclicity:
    prob += V[0] == V[T-1] + inflow[T-1] - Q[T-1] + s_plus - s_minus

    # Drain target (<= 375 m³ at least once)
    if d is not None:
        BIG_M = (MAX_VOL - MIN_VOL)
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

    # Penalty for slack (make it dominant over cost scale)
    PENALTY = 1e6
    prob += pulp.lpSum(total_cost_terms) + PENALTY * (s_plus + s_minus)

    # Solve with time limit and verbose output
    try:
        solver = pulp.PULP_CBC_CMD(msg=1, timeLimit=time_limit)
        print("[MILP] Starting solver...", flush=True)
        status = prob.solve(solver)
        status_text = pulp.LpStatus.get(status, str(status))
        print(f"[MILP] Solver finished with status: {status_text}", flush=True)
    except Exception as e:
        return None, f"PuLP solver error: {e}"

    if not status_text.lower().startswith("optimal"):
        return None, f"PuLP status: {status_text}"

    # Extract solution
    U = {p: np.array([int(pulp.value(u[p][t])) for t in range(T)], dtype=int) for p in all_pumps}
    V_sol = np.array([float(pulp.value(V[t])) for t in range(T)])
    Q_sol = np.array([float(pulp.value(Q[t])) for t in range(T)])
    s_val = float(pulp.value(s_plus) - pulp.value(s_minus))

    # Build schedule arrays
    small_on_counts = sum(U[p] for p in pumps_small)
    large_on_counts = sum(U[p] for p in pumps_large)
    step_energy = SMALL_STEP_E * small_on_counts + LARGE_STEP_E * large_on_counts

    # Postcompute head (not used in objective)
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
        "cyc_slack": s_val
    }
    return result, status_text

# -----------------------------
# Heuristic fallback
# -----------------------------
def heuristic_schedule(inflow: np.ndarray, price: np.ndarray, level_from_volume, use_s2_block: bool = True):
    """
    Construct a feasible schedule:
    - S1 ON all day (>=1 pump ON rule)
    - Optionally place one 8-step block for S2
    - For the 6 large pumps, place one contiguous block each (lengths chosen to meet near-cyclic totals),
      at cheapest feasible times using a prefix-buffer constraint that enforces volume >= 350 m³.
    Returns a dict with the full schedule arrays and per-pump block records.
    """
    # Base always-on small pump S1
    S1 = np.ones(T, dtype=int)
    # Prefix buffer relative to the lower bound: we can only pump "extra" up to buffer(t)
    buffer = np.cumsum(inflow - SMALL_STEP_VOL) + (DRAIN_TARGET - MIN_VOL)  # +25 m³ headroom

    # Decide total "extra" pumping target
    target_extra = float(np.sum(inflow) - T * SMALL_STEP_VOL)  # amount of extra pumped needed for start=end (could be non-multiple of 25)
    # Choose near-cyclic totals with 8-step S2 option if it reduces the mismatch while feasible
    best_combo = None
    combos = []
    # Option 1: S2 off, pick large units near target
    nL_only = int(round(target_extra / LARGE_STEP_VOL))
    for nL in (max(0, nL_only - 2), max(0, nL_only - 1), nL_only, nL_only + 1, nL_only + 2):
        combos.append(("S2_off", 0, nL))
    # Option 2: one S2 block (8 steps)
    if use_s2_block:
        s2_units = 8
        # compute large units around the remainder
        rem = target_extra - s2_units * SMALL_STEP_VOL
        nL_only = int(round(rem / LARGE_STEP_VOL))
        for nL in (max(0, nL_only - 2), max(0, nL_only - 1), nL_only, nL_only + 1, nL_only + 2):
            combos.append(("S2_on", s2_units, nL))

    # Evaluate combos by (absolute mismatch, then cost proxy)
    # cost proxy ~ energy per m3: prefer large pumps over small for extra volume
    def combo_score(tag, s2_units, nL_units):
        pumped_extra = s2_units * SMALL_STEP_VOL + nL_units * LARGE_STEP_VOL
        mismatch = abs(pumped_extra - target_extra)
        # simple cost proxy: small extra is more costly per m3 than large
        proxy_cost = s2_units * (SMALL_STEP_E / SMALL_STEP_VOL) + nL_units * (LARGE_STEP_E / LARGE_STEP_VOL)
        # ensure feasibility upper-bound by buffer end (so we won't end below MIN_VOL)
        feasible_total = pumped_extra <= (buffer[-1] + 1e-6) + (SMALL_STEP_VOL if tag == "S2_off" else 0.0)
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
        # fall back to the max feasible large units under buffer
        nL_units = int(math.floor(buffer[-1] / LARGE_STEP_VOL))
        chosen = ("S2_off", 0, nL_units)

    tag, s2_units, nL_units = chosen

    # Split nL_units into 6 contiguous blocks (lengths >=8) that sum to nL_units
    # Greedy: give each pump floor(nL_units/6), distribute the remainder by +1 each, ensuring >=8
    base_len = nL_units // LARGE_COUNT
    rem = nL_units % LARGE_COUNT
    lengths = [max(MIN_UP, base_len + (1 if i < rem else 0)) for i in range(LARGE_COUNT)]
    # adjust down if lengths sum overshoots nL_units due to MIN_UP
    while sum(lengths) > nL_units:
        # reduce the largest length > MIN_UP
        idx = np.argmax(lengths)
        if lengths[idx] > MIN_UP:
            lengths[idx] -= 1
        else:
            break
    # If still undershoot, add +1 to the cheapest positions at placement time

    # Place blocks in cheapest feasible windows subject to prefix buffer
    order = np.argsort(price)  # indices of steps by ascending price
    nL_per_step = np.zeros(T, dtype=int)
    s2_per_step = np.zeros(T, dtype=int)
    pumped_extra_prefix = np.zeros(T)
    large_blocks = []
    small_blocks = []

    def can_place(add_vec: np.ndarray) -> bool:
        new_prefix = pumped_extra_prefix + np.cumsum(add_vec)
        return np.all(new_prefix <= buffer + 1e-6)

    # helper to choose best start for a block of given length
    def place_one_block(length: int, vol_per_step: float, energy_per_step: float) -> Optional[int]:
        best_start = None
        best_cost = float("inf")
        for s in range(0, T - length + 1):
            add = np.zeros(T); add[s:s+length] += vol_per_step
            if can_place(add):
                cost = float(price[s:s+length].sum()) * energy_per_step
                if cost < best_cost:
                    best_cost, best_start = cost, s
        if best_start is not None:
            # commit
            add = np.zeros(T); add[best_start:best_start+length] += vol_per_step
            pumped_extra_prefix[:] = pumped_extra_prefix + np.cumsum(add)
        return best_start

    # Place large pump blocks (longer ones first)
    for L_len in sorted(lengths, reverse=True):
        s = place_one_block(L_len, LARGE_STEP_VOL, LARGE_STEP_E)
        if s is None:
            # If couldn't place this length, shorten to MIN_UP and retry once
            if L_len > MIN_UP:
                s = place_one_block(MIN_UP, LARGE_STEP_VOL, LARGE_STEP_E)
                if s is not None:
                    L_len = MIN_UP
            if s is None:
                # give up on this block
                continue
        nL_per_step[s:s+L_len] += 1
        large_blocks.append((s, L_len))

    # Place S2 block if requested
    if tag == "S2_on" and s2_units >= MIN_UP:
        s = place_one_block(MIN_UP, SMALL_STEP_VOL, SMALL_STEP_E)
        if s is not None:
            s2_per_step[s:s+MIN_UP] = 1
            small_blocks.append((s, MIN_UP))

    # Build per-pump arrays from blocks
    S2_arr = s2_per_step.astype(int)
    S1_arr = np.ones(T, dtype=int)
    Lpumps = []
    for s, L_len in large_blocks:
        arr = np.zeros(T, dtype=int); arr[s:s+L_len] = 1
        Lpumps.append(arr)
    # Pad with zeros for pumps we didn't use
    while len(Lpumps) < LARGE_COUNT:
        Lpumps.append(np.zeros(T, dtype=int))

    # Volumes & head trajectory
    V = np.zeros(T, dtype=float)
    V[0] = DRAIN_TARGET  # start at 375 to hit drain target once
    pumped = np.zeros(T, dtype=float)
    for t in range(T):
        small_on = S1_arr[t] + S2_arr[t]
        large_on = nL_per_step[t]
        pumped[t] = small_on * SMALL_STEP_VOL + large_on * LARGE_STEP_VOL
        if t < T-1:
            V[t+1] = V[t] + inflow[t] - pumped[t]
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
        "eff_head": eff_head
    }
    return result

# -----------------------------
# Build schedule & summary
# -----------------------------
def build_outputs(times: List[str], inflow: np.ndarray, price: np.ndarray, level_from_volume,
                  solution: Dict, outdir: str, head_adjust: bool) -> Tuple[str, str]:
    os.makedirs(outdir, exist_ok=True)

    pumps_small = [f"S{i+1}" for i in range(SMALL_COUNT)]
    pumps_large = [f"L{i+1}" for i in range(LARGE_COUNT)]
    cols = []

    if solution["engine"] == "MILP":
        U = solution["U"]
        V = solution["V"]
        Q = solution["Q"]
        levels = solution["levels"]
        eff_head = solution["eff_head"]
        # Compose per-pump columns
        S1 = U["S1"]
        S2 = U["S2"] if "S2" in U else np.zeros(T, dtype=int)
        Lcols = [U[p] for p in pumps_large]

    else:  # HEURISTIC
        S1 = solution["S1"]
        S2 = solution["S2"]
        Lcols = solution["L_individual"]
        V = solution["V"]
        levels = solution["levels"]
        eff_head = solution["eff_head"]
        Q = solution["pumped"]

    # Energy/cost per step
    small_on_counts = S1 + S2
    large_on_counts = np.sum(np.vstack(Lcols), axis=0)
    step_energy = SMALL_STEP_E * small_on_counts + LARGE_STEP_E * large_on_counts
    if head_adjust:
        head_ratio = np.maximum(0.0, eff_head) / 30.0
        step_energy_adj = step_energy * head_ratio
    else:
        step_energy_adj = step_energy.copy()

    step_cost = step_energy * price
    step_cost_adj = step_energy_adj * price

    # End volumes per row
    V_end = np.zeros(T, dtype=float)
    for t in range(T-1):
        V_end[t] = V[t] + inflow[t] - Q[t]
    V_end[T-1] = V[T-1] + inflow[T-1] - Q[T-1]

    # Assemble schedule dataframe
    schedule = pd.DataFrame({
        "time": times,
        "inflow_m3": inflow,
        "price_eur_per_kwh": price,
        "volume_start_m3": V,
        "water_level_m": levels,
        "effective_head_m": eff_head,
        "S1_ON": S1.astype(int),
        "S2_ON": S2.astype(int),
        "pumped_m3": Q,
        "energy_kwh": step_energy,
        "energy_kwh_head_adj": step_energy_adj,
        "cost_eur": step_cost,
        "cost_eur_head_adj": step_cost_adj,
        "volume_end_m3": V_end
    })
    # add individual large pump columns
    for i, arr in enumerate(Lcols):
        schedule[f"L{i+1}_ON"] = np.asarray(arr, dtype=int)

    # Reorder columns a bit
    pump_cols = ["S1_ON", "S2_ON"] + [f"L{i+1}_ON" for i in range(LARGE_COUNT)]
    schedule = schedule[["time", "inflow_m3", "price_eur_per_kwh",
                         "volume_start_m3", "volume_end_m3",
                         "water_level_m", "effective_head_m"] + pump_cols +
                        ["pumped_m3", "energy_kwh", "energy_kwh_head_adj", "cost_eur", "cost_eur_head_adj"]]

    # Summary
    total_inflow = float(inflow.sum())
    total_pumped = float(Q.sum())
    start_vol = float(V[0])
    end_vol = float(V_end[-1])
    min_vol = float(min(V.min(), V_end.min()))
    max_vol = float(max(V.max(), V_end.max()))
    total_energy = float(step_energy.sum())
    total_energy_adj = float(step_energy_adj.sum())
    total_cost = float(step_cost.sum())
    total_cost_adj = float(step_cost_adj.sum())

    drain_required = total_inflow <= INFLOW_WAIVER
    drain_reached = bool((V <= DRAIN_TARGET + 1e-6).any()) if drain_required else True
    drain_idx = int(np.where(V <= DRAIN_TARGET + 1e-6)[0][0]) if drain_reached and drain_required else None
    drain_time = times[drain_idx] if drain_idx is not None else ""

    # Global pump rule check
    at_least_one = (small_on_counts + large_on_counts) >= 1
    violation_flags = []
    if not at_least_one.all():
        violation_flags.append("Global '>=1 pump ON' violated.")
    if (V < MIN_VOL - 1e-6).any() or (V > MAX_VOL + 1e-6).any():
        violation_flags.append("Safe volume bounds violated.")
    if drain_required and not drain_reached:
        violation_flags.append("Drain target not reached.")
    cyc_mismatch = end_vol - start_vol

    # Save files
    sched_path = os.path.join(outdir, "pump_schedule_24h.csv")
    summ_path = os.path.join(outdir, "pump_schedule_summary.csv")
    schedule.to_csv(sched_path, index=False)
    summary = pd.DataFrame({
        "metric": [
            "Engine",
            "Total inflow (m3)",
            "Total pumped (m3)",
            "Total energy (kWh)",
            "Total cost (€)",
            "Total energy (head-adj kWh)",
            "Total cost (head-adj €)",
            "Start volume (m3)",
            "End volume (m3)",
            "ΔV end - start (m3)",
            "Minimum tank volume (m3)",
            "Maximum tank volume (m3)",
            "Drain target required?",
            "Drain target reached?",
            "Drain reached at (time)",
            "Constraint violations"
        ],
        "value": [
            solution.get("engine", "UNKNOWN"),
            f"{total_inflow:.3f}",
            f"{total_pumped:.3f}",
            f"{total_energy:.3f}",
            f"{total_cost:.3f}",
            f"{total_energy_adj:.3f}",
            f"{total_cost_adj:.3f}",
            f"{start_vol:.3f}",
            f"{end_vol:.3f}",
            f"{cyc_mismatch:.3f}",
            f"{min_vol:.3f}",
            f"{max_vol:.3f}",
            "No (waived)" if not drain_required else "Yes",
            "Yes" if drain_reached else "No",
            drain_time,
            "; ".join(violation_flags) if violation_flags else "None"
        ]
    })
    summary.to_csv(summ_path, index=False)

    # Print a human-readable summary to stdout
    print("=== Pump Scheduling Summary ===")
    print(f"Engine: {solution.get('engine', 'UNKNOWN')}")
    print(f"Total inflow: {total_inflow:.3f} m3")
    print(f"Total pumped: {total_pumped:.3f} m3")
    print(f"Energy: {total_energy:.1f} kWh  |  Cost: €{total_cost:.2f}")
    if head_adjust:
        print(f"(Head-adjusted) Energy: {total_energy_adj:.1f} kWh  |  Cost: €{total_cost_adj:.2f}")
    print(f"Start vol: {start_vol:.3f} m3   End vol: {end_vol:.3f} m3   ΔV: {cyc_mismatch:.3f} m3")
    print(f"Min/Max tank volume: {min_vol:.3f} / {max_vol:.3f} m3")
    print(f"Drain target required: {'Yes' if drain_required else 'No (waived)'}")
    print(f"Drain target reached: {'Yes' if drain_reached else 'No'}  at {drain_time if drain_time else '-'}")
    if violation_flags:
        print("Constraint violations:", "; ".join(violation_flags))
    else:
        print("Constraint violations: None")

    return sched_path, summ_path

# -----------------------------
# Main
# -----------------------------
def main():
    ap = argparse.ArgumentParser(description="Optimize a 24h wastewater pump schedule (15-min resolution).")
    ap.add_argument("--flow", required=True, help="CSV with inflow (m3/15min) and price (€/kWh).")
    ap.add_argument("--map", required=True, help="CSV with volume↔level mapping.")
    ap.add_argument("--day", type=int, default=0, help="0-based day index if the flow file contains multiple days.")
    ap.add_argument("--outdir", default=".", help="Output directory for CSVs.")
    ap.add_argument("--head-adjust", action="store_true", help="Also compute head-adjusted energy/cost (reporting only).")
    ap.add_argument("--force-heuristic", action="store_true", help="Skip PuLP MILP and use heuristic directly.")
    ap.add_argument("--milp-timeout", type=int, default=60, help="Time limit in seconds for MILP solver (default: 60).")
    args = ap.parse_args()

    # Load inputs
    _, inflow, price, times = load_flow_price(args.flow, args.day)
    level_from_volume = load_vol_level_map(args.map)

    # Decide if drain is required
    total_inflow = float(inflow.sum())
    drain_required = total_inflow <= INFLOW_WAIVER

    solution = None
    note = None
    if not args.force_heuristic:
        solution, note = try_milp(inflow, price, level_from_volume, drain_required, time_limit=args.milp_timeout)

    if solution is None:
        # fall back to heuristic
        solution = heuristic_schedule(inflow, price, level_from_volume, use_s2_block=True)
        if note:
            print(f"[MILP note] {note}")

    sched_path, summ_path = build_outputs(times, inflow, price, level_from_volume,
                                          solution, outdir=args.outdir, head_adjust=args.head_adjust)
    print("\nWrote:")
    print("  -", sched_path)
    print("  -", summ_path)

if __name__ == "__main__":
    main()
