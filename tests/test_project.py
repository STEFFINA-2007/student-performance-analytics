"""Run with:  python -m pytest -q"""
import io
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from modules import data_cleaning as cleaning
from modules import performance_analysis as analysis
from modules import visualizations as charts
from modules.data_loader import REQUIRED_COLUMNS, SUBJECTS, DatasetError, load_dataset
from modules.grade_calculator import assign_grades, validate_thresholds

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "sample_students.csv"
HEADER = ",".join(REQUIRED_COLUMNS)


def csv(*rows):
    return "\n".join((HEADER,) + rows).encode()


def pipeline(source=SAMPLE, method="median"):
    cleaned, _ = cleaning.clean_dataset(load_dataset(source), method)
    return analysis.analyze_students(cleaned)


def test_sample_loads_with_known_problems():
    df = load_dataset(SAMPLE)
    assert len(df) == 126 and df["Student ID"].nunique() == 120
    assert df.duplicated().sum() == 6
    assert df.drop_duplicates()[SUBJECTS].isna().sum().sum() == 14
    assert cleaning.missing_counts(df)["Missing values"].sum() == df[SUBJECTS].isna().sum().sum()


def test_upload_from_file_object_and_flexible_headers():
    text = "student_id, STUDENT NAME ,mathematics,science,english,computer science,social science,Extra\n001,A,1,2,3,4,5,x"
    df = load_dataset(io.BytesIO(text.encode("utf-8-sig")))
    assert list(df.columns) == REQUIRED_COLUMNS and df.loc[0, "Student ID"] == "001"


@pytest.mark.parametrize("raw, message", [
    (b"", "empty"),
    (b"\x00\x01binary", "not a plain CSV"),
    (b"\xff\xfe\xfa", "UTF-8"),
    (b"Student ID,Student Name\n1,A", "Missing required"),
    (HEADER.encode(), "no student rows"),
    (csv("1,A,abc,2,3,4,5"), "non-numeric"),
    (csv("1,A,101,2,3,4,5"), "outside"),
    (csv("1,A,-1,2,3,4,5"), "outside"),
    (csv("1,A,inf,2,3,4,5"), "outside"),
    (csv(",A,1,2,3,4,5"), "blank"),
    (csv("1,A,1,2,3,4,5,6,7"), "could not be read"),
    ((HEADER + ",Science\n1,A,1,2,3,4,5,6").encode(), "more than once"),
])
def test_invalid_files(raw, message):
    with pytest.raises(DatasetError, match=message):
        load_dataset(raw)


@pytest.mark.parametrize("method", list(cleaning.MISSING_METHODS))
def test_cleaning_methods_do_not_touch_original(method):
    original = load_dataset(SAMPLE)
    snapshot = original.copy()
    cleaned, report = cleaning.clean_dataset(original, method)
    pd.testing.assert_frame_equal(original, snapshot)
    assert report["duplicates_removed"] == 6
    assert len(cleaned) == (106 if method == "drop" else 120)
    assert cleaned[SUBJECTS].isna().sum().sum() == (14 if method == "keep" else 0)
    analysis.generate_insights(analysis.analyze_students(cleaned))


def test_median_fill_value():
    df = load_dataset(csv("1,A,10,1,1,1,1", "2,B,20,1,1,1,1", "3,C,90,1,1,1,1", "4,D,,1,1,1,1"))
    cleaned, _ = cleaning.clean_dataset(df, "median")
    assert cleaned.loc[3, "Mathematics"] == 20


def test_conflicting_ids():
    df = load_dataset(csv("1,A,1,1,1,1,1", "1,A,2,1,1,1,1"))
    assert cleaning.conflicting_ids(df) == ["1"]


def test_grade_boundaries():
    scores = pd.Series([100, 90, 89.99, 80, 79.99, 70, 60, 50, 49.99, 0, np.nan])
    assert list(assign_grades(scores)) == ["A", "A", "B", "B", "C", "C", "D", "E", "F", "F", "N/A"]
    custom = {"A": 85, "B": 75, "C": 65, "D": 55, "E": 40}
    assert list(assign_grades(pd.Series([85, 40, 39]), custom)) == ["A", "E", "F"]
    with pytest.raises(ValueError):
        validate_thresholds({"A": 80, "B": 80, "C": 70, "D": 60, "E": 50})


def test_calculations_by_hand():
    results = pipeline(csv("1,A,90,90,90,90,90", "2,B,40,40,40,40,40", "3,C,100,40,60,80,70"))
    assert list(results["Average"]) == [90, 40, 70]
    assert list(results["Total"]) == [450, 200, 350]
    assert list(results["Rank"]) == [1, 3, 2]
    summary = analysis.class_summary(results)
    assert summary["overall_average"] == pytest.approx(200 / 3)
    assert summary["pass_percentage"] == pytest.approx(200 / 3)
    assert summary["fail_percentage"] == pytest.approx(100 / 3)
    subjects = analysis.subject_summary(results).set_index("Subject")
    assert subjects.loc["Mathematics", "Average"] == pytest.approx(76.67)
    assert list(analysis.top_students(results, 1)["Student ID"]) == ["1"]
    assert list(analysis.bottom_students(results, 1)["Student ID"]) == ["2"]
    assert set(analysis.needs_improvement(results)["Student ID"]) == {"2", "3"}


def test_charts_render():
    results = pipeline()
    subjects = analysis.subject_summary(results)
    figures = [
        charts.subject_average_chart(subjects),
        charts.grade_pie_chart(analysis.grade_distribution(results)),
        charts.score_histogram(results["Average"]),
        charts.top_students_chart(analysis.top_students(results)),
        charts.subject_comparison_chart(subjects),
        charts.subject_boxplot(results, subjects),
    ]
    for figure in figures:
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png")
        assert buffer.getvalue().startswith(b"\x89PNG")


def test_report_downloads():
    results = pipeline()
    exported = pd.read_csv(io.BytesIO(analysis.safe_csv(results)), encoding="utf-8-sig")
    assert len(exported) == 120 and {"Average", "Grade", "Result", "Rank"} <= set(exported.columns)
    _, report = cleaning.clean_dataset(load_dataset(SAMPLE))
    from modules.grade_calculator import DEFAULT_THRESHOLDS
    assert "Lowest-performing subject" in analysis.summary_report(results, 50, report, DEFAULT_THRESHOLDS)
    risky = pipeline(csv("1,=1+1,1,1,1,1,1"))
    assert b"'=1+1" in analysis.safe_csv(risky)


def app():
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)


@pytest.mark.parametrize("page", ["Dashboard", "Upload Dataset", "Data Overview", "Performance Analysis",
                                  "Grade Distribution", "Insights & Reports", "About Project"])
def test_every_page_runs(page):
    test = app().run()
    test.sidebar.radio[0].set_value(page).run()
    assert not test.exception and not test.error


def test_cleaning_choice_persists_across_pages():
    test = app().run()
    test.sidebar.radio[0].set_value("Data Overview").run()
    test.selectbox(key="widget_method").set_value("drop").run()
    test.sidebar.radio[0].set_value("Dashboard").run()
    assert test.session_state["method"] == "drop" and not test.exception
    assert any(">106<" in block.value for block in test.markdown)


def test_grade_rules_apply_reject_and_reset():
    test = app().run()
    test.sidebar.radio[0].set_value("Grade Distribution").run()
    test.number_input(key="cut_A").set_value(75)
    next(b for b in test.button if b.label == "Apply rules").click().run()
    assert test.error and test.session_state["thresholds"]["A"] == 90
    test.number_input(key="cut_A").set_value(95)
    next(b for b in test.button if b.label == "Apply rules").click().run()
    assert test.session_state["thresholds"]["A"] == 95
    next(b for b in test.button if b.label == "Reset to defaults").click().run()
    assert test.session_state["thresholds"]["A"] == 90 and not test.exception


def test_bad_file_shows_error_in_app():
    test = app()
    test.session_state["file_bytes"] = b"wrong,columns\n1,2"
    test.session_state["file_name"] = "bad.csv"
    test.run()
    assert "Missing required" in test.error[0].value and not test.exception
    test.sidebar.radio[0].set_value("Upload Dataset").run()
    next(b for b in test.button if b.label == "Use sample dataset").click().run()
    assert test.session_state["file_bytes"] is None and not test.error
