"""Configurable letter grading."""
import numpy as np
import pandas as pd

# Minimum average needed for each grade, highest first. Edit here to change defaults.
DEFAULT_THRESHOLDS = {"A": 90, "B": 80, "C": 70, "D": 60, "E": 50}
FAIL_GRADE = "F"
NO_GRADE = "N/A"
GRADE_ORDER = list(DEFAULT_THRESHOLDS) + [FAIL_GRADE]


def validate_thresholds(thresholds: dict) -> None:
    cutoffs = [thresholds[grade] for grade in DEFAULT_THRESHOLDS]
    if any(not 0 <= value <= 100 for value in cutoffs):
        raise ValueError("Grade cut-offs must be between 0 and 100.")
    if any(higher <= lower for higher, lower in zip(cutoffs, cutoffs[1:])):
        raise ValueError("Cut-offs must decrease from A to E (A > B > C > D > E).")


def assign_grades(scores: pd.Series, thresholds: dict = None) -> pd.Series:
    """A score gets the first grade whose minimum it reaches (89.5 is a B)."""
    thresholds = thresholds or DEFAULT_THRESHOLDS
    validate_thresholds(thresholds)
    values = scores.to_numpy(dtype=float)
    conditions = [values >= thresholds[grade] for grade in DEFAULT_THRESHOLDS]
    grades = np.select(conditions, list(DEFAULT_THRESHOLDS), default=FAIL_GRADE)
    grades = np.where(np.isnan(values), NO_GRADE, grades)
    return pd.Series(grades, index=scores.index, name="Grade")
