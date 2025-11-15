import pandas as pd
from datetime import datetime
from pathlib import Path

# --- Load and pre-process F1_pred.csv once ---

# Adjust the path if needed
CSV_PATH = Path(__file__).parent.parent.parent / "data" / "F1_pred.csv"

raw_df = pd.read_csv(CSV_PATH)

# Parse timestamps
raw_df["timestamp"] = pd.to_datetime(
    raw_df["Time stamp"],
    format="%d.%m.%Y %H.%M.%S",  # matches "15.11.2024 0.00.00"
    dayfirst=True,
)

# Use timestamp as index and sort
pred_df = raw_df.set_index("timestamp").sort_index()

# Derive weekday (0 = Monday, 6 = Sunday) and time-of-day in minutes
pred_df["weekday_idx"] = pred_df.index.weekday  # 0..6
pred_df["time_mins"] = pred_df.index.hour * 60 + pred_df.index.minute

# Build a weekly pattern: for each weekday, a 96-length array of 15-min values
week_patterns = {}
for w in range(7):  # 0=Mon, 1=Tue, ..., 6=Sun
    day_df = pred_df[pred_df["weekday_idx"] == w].sort_values("time_mins")
    # Assumes there are exactly 96 points per weekday
    week_patterns[w] = day_df["Inflow F1"].to_numpy()


# --- Helper: flexible date+time parser ---


def _parse_datetime(day: str, time_str: str) -> datetime:
    """
    Parse 'day' and 'time_str' into a datetime.

    Examples of valid inputs:
    day='15.11.2024', time='00:00'
    day='2024-11-15', time='13:15'
    """
    candidates = [
        "%d.%m.%Y %H:%M",
        "%d.%m.%Y %H.%M",
        "%d.%m.%Y %H.%M.%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %H:%M:%S",
    ]
    text = f"{day} {time_str}"
    for fmt in candidates:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError(f"Could not parse '{text}' with any known format.")


# --- Main function: 24h F1 forecast using weekday pattern ---


def get_f1_prediction_24h(day: str, time_str: str) -> list[float]:
    """
    Return a 24h F1 prediction (96 x 15-min steps) based on weekday pattern.

    1. Converts the given day to a weekday (Mon–Sun).
    2. Uses the corresponding weekday in F1_pred as pattern.
    3. Starts from the given time-of-day and continues for 24h,
       rolling over to the next weekday as needed.

    Parameters
    ----------
    day : str
        Date, e.g. '15.11.2024' or '2024-11-15'.
    time_str : str
        Time at 15-minute resolution, e.g. '00:00', '13:15', '23:45'.

    Returns
    -------
    list[float]
        96 predicted 'Inflow F1' values for the next 24 hours.
    """
    dt = _parse_datetime(day, time_str)

    # Convert to weekday index: Monday=0, Sunday=6
    weekday_idx = dt.weekday()

    # Time-of-day in minutes
    minutes = dt.hour * 60 + dt.minute

    # Require 15-minute grid (0, 15, 30, 45, ...)
    if minutes % 15 != 0:
        raise ValueError(
            "Time must be at a 15-minute interval (e.g. '00:00', '13:15', '23:45')."
        )

    slot = minutes // 15  # 0..95 within that weekday

    preds: list[float] = []
    cur_day = weekday_idx
    cur_slot = slot

    for _ in range(96):  # 24h / 15min = 96 steps
        day_pattern = week_patterns[cur_day]
        preds.append(float(day_pattern[cur_slot]))

        # Move 15 minutes forward
        cur_slot += 1
        if cur_slot == 96:  # passed 23:45 -> wrap to next day at 00:00
            cur_slot = 0
            cur_day = (cur_day + 1) % 7

    return preds


# --- Optional convenience: use *today* as the day ---


def get_f1_prediction_24h_today(time_str: str) -> list[float]:
    """
    Same as get_f1_prediction_24h, but uses today's date automatically.
    """
    today = datetime.today()
    day_str = today.strftime("%d.%m.%Y")
    return get_f1_prediction_24h(day_str, time_str)
