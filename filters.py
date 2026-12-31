"""Data loading, cleaning and filtering."""
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"


def find_dataset() -> Path:
    files = sorted(DATA_DIR.glob("*.csv"))
    if not files:
        raise FileNotFoundError("Put a CSV file inside the data/ folder.")
    return files[0]


def clean_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return the cleaned frame and a report of what changed."""
    df = raw.drop_duplicates().copy()
    report = {"Rows in raw file": len(raw), "Duplicate rows removed": len(raw) - len(df),
              "Missing cells in raw file": int(raw.isna().sum().sum())}

    # ID-like columns: a missing value means no agent / company was involved
    for col in ["agent", "company"]:
        if col in df:
            df[col] = df[col].astype("Int64").astype("string").fillna("None")

    # Build one real date from the separate year / month / day columns
    parts = ["arrival_date_year", "arrival_date_month", "arrival_date_day_of_month"]
    if set(parts) <= set(df.columns):
        text = df[parts[0]].astype(str) + "-" + df[parts[1]].astype(str) + "-" + df[parts[2]].astype(str)
        df["arrival_date"] = pd.to_datetime(text, format="%Y-%B-%d")

    # Any other column named like a date
    for col in df.columns:
        if col.endswith("_date") and not pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = pd.to_datetime(df[col], errors="coerce")

    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            if df[col].isna().any():
                df[col] = df[col].fillna(df[col].median())
        else:
            df[col] = df[col].astype("string").str.strip().fillna("Unknown")

    if "is_canceled" in df:
        df["booking_status"] = np.where(df["is_canceled"] == 1, "Canceled", "Not canceled")
    if {"stays_in_weekend_nights", "stays_in_week_nights"} <= set(df.columns):
        df["total_nights"] = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    if {"adults", "children", "babies"} <= set(df.columns):
        df["total_guests"] = df["adults"] + df["children"] + df["babies"]
        before = len(df)
        df = df[df["total_guests"] > 0]
        report["Bookings with zero guests removed"] = before - len(df)
    if "adr" in df:  # average daily rate: negative or extreme values are entry errors
        before = len(df)
        df = df[df["adr"].between(0, 1000)]
        report["Invalid room rates removed"] = before - len(df)

    report["Rows after cleaning"] = len(df)
    return df.reset_index(drop=True), report


def load_data() -> tuple[pd.DataFrame, dict]:
    return clean_data(pd.read_csv(find_dataset()))


def column_types(df: pd.DataFrame) -> tuple[list, list, list]:
    dates = [c for c in df if pd.api.types.is_datetime64_any_dtype(df[c])]
    nums = [c for c in df if pd.api.types.is_numeric_dtype(df[c])]
    cats = [c for c in df if c not in dates and c not in nums]
    # 0/1 flags and very small integer codes are not useful as measures
    nums = [c for c in nums if df[c].nunique() > 2]
    return dates, nums, cats


def apply_filters(df, date_col=None, date_range=None, cat_col=None, cat_values=(),
                  multi_col=None, multi_values=(), num_col=None, num_range=None, search=""):
    mask = pd.Series(True, index=df.index)
    if date_col and date_range and len(date_range) == 2:
        start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
        mask &= df[date_col].between(start, end)
    for col, values in [(cat_col, cat_values), (multi_col, multi_values)]:
        if col and values:
            mask &= df[col].isin(values)
    if num_col and num_range:
        mask &= df[num_col].between(*num_range)
    if search.strip():
        hit = pd.Series(False, index=df.index)
        for col in column_types(df)[2]:
            hit |= df[col].str.contains(search.strip(), case=False, regex=False, na=False)
        mask &= hit
    return df[mask]
