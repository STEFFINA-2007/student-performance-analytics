"""Student, subject and class level calculations."""
import numpy as np
import pandas as pd

from .data_loader import SUBJECTS
from .grade_calculator import GRADE_ORDER, assign_grades

DEFAULT_PASS_MARK = 50


def analyze_students(df: pd.DataFrame, thresholds: dict = None,
                     pass_mark: float = DEFAULT_PASS_MARK) -> pd.DataFrame:
    """Add Total, Average, Grade, Result, weak subjects and Rank to a copy of df."""
    result = df.copy()
    marks = result[SUBJECTS]
    result["Total"] = marks.sum(axis=1, min_count=1)
    average = marks.mean(axis=1)  # ignores blank marks
    result["Average"] = average.round(2)
    # Grade and pass/fail use the rounded value that the user sees.
    result["Grade"] = assign_grades(result["Average"], thresholds)
    result["Result"] = np.select(
        [result["Average"].isna(), result["Average"] >= pass_mark], ["N/A", "Pass"], default="Fail"
    )
    result["Subjects Below Pass Mark"] = [
        ", ".join(subject for subject in SUBJECTS if row[subject] < pass_mark)
        for _, row in marks.iterrows()
    ]
    result["Rank"] = result["Average"].rank(method="min", ascending=False).astype("Int64")
    return result


def subject_summary(results: pd.DataFrame, pass_mark: float = DEFAULT_PASS_MARK) -> pd.DataFrame:
    rows = []
    for subject in SUBJECTS:
        values = results[subject].dropna().to_numpy(dtype=float)
        if values.size == 0:
            continue
        rows.append({
            "Subject": subject,
            "Average": round(float(np.mean(values)), 2),
            "Median": float(np.median(values)),
            "Highest": float(np.max(values)),
            "Lowest": float(np.min(values)),
            "Std Dev": round(float(np.std(values)), 2),
            "Pass %": round(float(np.mean(values >= pass_mark) * 100), 1),
        })
    return pd.DataFrame(rows)


def class_summary(results: pd.DataFrame) -> dict:
    graded = results.dropna(subset=["Average"])
    if graded.empty:
        raise ValueError("No student has any marks to analyse with the current cleaning settings.")
    averages = graded["Average"].to_numpy(dtype=float)
    passed = int((graded["Result"] == "Pass").sum())
    return {
        "total_students": len(results),
        "graded_students": len(graded),
        "overall_average": float(np.mean(averages)),
        "median_average": float(np.median(averages)),
        "std_dev": float(np.std(averages)),
        "highest_average": float(np.max(averages)),
        "lowest_average": float(np.min(averages)),
        "highest_mark": float(np.nanmax(graded[SUBJECTS].to_numpy(dtype=float))),
        "passed": passed,
        "failed": len(graded) - passed,
        "pass_percentage": passed / len(graded) * 100,
        "fail_percentage": (len(graded) - passed) / len(graded) * 100,
    }


def top_students(results: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    ordered = results.dropna(subset=["Average"]).sort_values(
        ["Average", "Student ID"], ascending=[False, True])
    return ordered.head(n)


def bottom_students(results: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    ordered = results.dropna(subset=["Average"]).sort_values(["Average", "Student ID"])
    return ordered.head(n)


def needs_improvement(results: pd.DataFrame) -> pd.DataFrame:
    """Students who failed overall or are below the pass mark in any subject."""
    flagged = (results["Result"] == "Fail") | (results["Subjects Below Pass Mark"] != "")
    return results[flagged].sort_values("Average")


def grade_distribution(results: pd.DataFrame) -> pd.Series:
    return results["Grade"].value_counts().reindex(GRADE_ORDER, fill_value=0)


def generate_insights(results: pd.DataFrame, pass_mark: float = DEFAULT_PASS_MARK) -> list:
    """Return (title, sentence) pairs calculated from the current data."""
    summary = class_summary(results)
    subjects = subject_summary(results, pass_mark)
    averages = subjects["Average"]
    best = subjects[averages == averages.max()]["Subject"]
    worst = subjects[averages == averages.min()]["Subject"]
    top = top_students(results, 3)
    grades = grade_distribution(results)

    standing = summary["overall_average"]
    if standing >= 80:
        level = "strong"
    elif standing >= 65:
        level = "satisfactory"
    elif standing >= pass_mark:
        level = "moderate"
    else:
        level = "below the pass mark"

    top_text = "; ".join(f"{r['Student Name']} ({r['Average']:.2f})" for _, r in top.iterrows())
    grade_text = ", ".join(f"{grade}: {count}" for grade, count in grades.items())
    weak_count = len(needs_improvement(results))

    return [
        ("Overall class performance",
         f"The class average is {standing:.2f}, which is {level}. "
         f"{summary['passed']} of {summary['graded_students']} students "
         f"({summary['pass_percentage']:.1f}%) passed."),
        ("Highest-performing subject", f"{', '.join(best)} with an average of {averages.max():.2f}."),
        ("Lowest-performing subject", f"{', '.join(worst)} with an average of {averages.min():.2f}."),
        ("Top-performing students", f"{top_text}."),
        ("Students requiring improvement",
         f"{weak_count} student(s) failed overall or are below {pass_mark:g} in at least one subject."),
        ("Grade distribution", f"{grade_text}. The most common grade is {grades.idxmax()}."),
    ]


def safe_csv(df: pd.DataFrame) -> bytes:
    """CSV bytes, with text that a spreadsheet would run as a formula neutralised."""
    export = df.copy()
    for column in ["Student ID", "Student Name"]:
        if column in export:
            export[column] = export[column].map(
                lambda text: "'" + text if str(text).startswith(("=", "+", "-", "@")) else text)
    return export.to_csv(index=False).encode("utf-8-sig")


def summary_report(results: pd.DataFrame, pass_mark: float, cleaning: dict, thresholds: dict) -> str:
    """Plain-text report for download."""
    lines = ["STUDENT PERFORMANCE ANALYTICS - SUMMARY REPORT", "=" * 48, "",
             "Data preparation",
             f"  Missing-value method : {cleaning['method']}",
             f"  Values filled        : {cleaning['values_filled']}",
             f"  Students removed     : {cleaning['rows_dropped']}",
             f"  Duplicates removed   : {cleaning['duplicates_removed']}",
             f"  Pass mark (average)  : {pass_mark:g}",
             "  Grade minimums       : " + ", ".join(f"{g}={v:g}" for g, v in thresholds.items()),
             "", "Findings"]
    lines += [f"  - {title}: {text}" for title, text in generate_insights(results, pass_mark)]
    lines += ["", "Subject statistics", subject_summary(results, pass_mark).to_string(index=False)]
    return "\n".join(lines) + "\n"
