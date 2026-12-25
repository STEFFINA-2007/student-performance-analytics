"""Detect and handle missing values and duplicates. Inputs are never modified."""
import numpy as np
import pandas as pd

from .data_loader import SUBJECTS

MISSING_METHODS = {
    "median": "Fill with subject median",
    "mean": "Fill with subject mean",
    "zero": "Fill with 0 (treat as absent)",
    "drop": "Remove students with missing marks",
    "keep": "Leave blank (average the available marks)",
}


def missing_counts(df: pd.DataFrame) -> pd.DataFrame:
    counts = df[SUBJECTS].isna().sum()
    return pd.DataFrame({
        "Subject": counts.index,
        "Missing values": counts.to_numpy(),
        "Missing %": np.round(counts.to_numpy() / len(df) * 100, 1),
    })


def duplicate_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Every row (originals included) that has an identical copy."""
    return df[df.duplicated(keep=False)].sort_values("Student ID")


def conflicting_ids(df: pd.DataFrame) -> list:
    """Student IDs that appear with different names or marks."""
    unique_rows = df.drop_duplicates()
    repeated = unique_rows["Student ID"][unique_rows["Student ID"].duplicated()]
    return sorted(repeated.unique())


def clean_dataset(df: pd.DataFrame, method: str = "median", remove_duplicates: bool = True):
    """Return (cleaned copy, report of exactly what changed)."""
    if method not in MISSING_METHODS:
        raise ValueError(f"Unknown missing-value method: {method}")

    cleaned = df.copy()
    duplicates_removed = 0
    if remove_duplicates:
        before = len(cleaned)
        cleaned = cleaned.drop_duplicates()
        duplicates_removed = before - len(cleaned)

    missing_before = int(cleaned[SUBJECTS].isna().sum().sum())
    values_filled = 0
    rows_dropped = 0

    if method == "drop":
        before = len(cleaned)
        cleaned = cleaned.dropna(subset=SUBJECTS)
        rows_dropped = before - len(cleaned)
    elif method != "keep":
        if method == "zero":
            fill = {subject: 0.0 for subject in SUBJECTS}
        else:
            # Duplicates are removed first so copies do not bias the statistic.
            statistic = cleaned[SUBJECTS].median() if method == "median" else cleaned[SUBJECTS].mean()
            fill = statistic.round(1).fillna(0).to_dict()
        cleaned = cleaned.fillna(value=fill)
        values_filled = missing_before

    report = {
        "duplicates_removed": duplicates_removed,
        "values_filled": values_filled,
        "rows_dropped": rows_dropped,
        "method": MISSING_METHODS[method],
    }
    return cleaned.reset_index(drop=True), report
