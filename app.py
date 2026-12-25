"""Student Performance Analytics Dashboard. Run with:  streamlit run app.py"""
from html import escape
from pathlib import Path

import streamlit as st

from modules import data_cleaning as cleaning
from modules import performance_analysis as analysis
from modules import visualizations as charts
from modules.data_loader import REQUIRED_COLUMNS, SUBJECTS, DatasetError, load_dataset
from modules.grade_calculator import DEFAULT_THRESHOLDS, validate_thresholds

ROOT = Path(__file__).parent
SAMPLE_PATH = ROOT / "data" / "sample_students.csv"
PAGES = ["Dashboard", "Upload Dataset", "Data Overview", "Performance Analysis",
         "Grade Distribution", "Insights & Reports", "About Project"]

st.set_page_config(page_title="EduMetrics | Student Analytics", page_icon="🎓", layout="wide")
st.markdown(f"<style>{(ROOT / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True)

# Settings live in session_state so they survive switching pages.
DEFAULTS = {"file_bytes": None, "file_name": SAMPLE_PATH.name, "method": "median",
            "remove_duplicates": True, "thresholds": dict(DEFAULT_THRESHOLDS),
            "pass_mark": analysis.DEFAULT_PASS_MARK, "upload_key": 0}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)
state = st.session_state


# ---------- small UI helpers ----------
def header(title, subtitle):
    st.markdown(f"<div class='page-header'><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>",
                unsafe_allow_html=True)


def kpi_cards(items):
    cards = "".join(
        f"<div class='kpi'><span>{escape(label)}</span><strong>{escape(value)}</strong>"
        f"<small>{escape(note)}</small></div>" for label, value, note in items)
    st.markdown(f"<div class='kpi-grid'>{cards}</div>", unsafe_allow_html=True)


def card(key, title):
    box = st.container(key=f"card_{key}")
    box.markdown(f"<h3 class='card-title'>{escape(title)}</h3>", unsafe_allow_html=True)
    return box


def chart_card(key, title, figure):
    with card(key, title):
        st.pyplot(figure, width="stretch")


def table(df):
    st.dataframe(df, width="stretch", hide_index=True)


# ---------- settings callbacks ----------
def save_setting(name):
    state[name] = state[f"widget_{name}"]


def setting_widget(widget, label, name, **kwargs):
    """A widget whose value is remembered after leaving the page."""
    state[f"widget_{name}"] = state[name]
    return widget(label, key=f"widget_{name}", on_change=save_setting, args=(name,), **kwargs)


def use_sample():
    state.file_bytes, state.file_name = None, SAMPLE_PATH.name
    state.upload_key += 1  # clears the uploader box


# ---------- pages ----------
def dashboard_page(results, summary, subjects):
    header("Dashboard", "Class performance at a glance")
    kpi_cards([
        ("Total Students", f"{summary['total_students']}", "after data cleaning"),
        ("Overall Average Score", f"{summary['overall_average']:.2f}", "out of 100"),
        ("Highest Score", f"{summary['highest_average']:.2f}",
         f"best student average; top subject mark {summary['highest_mark']:g}"),
        ("Pass Percentage", f"{summary['pass_percentage']:.1f}%",
         f"{summary['passed']} passed, {summary['failed']} failed"),
    ])
    left, right = st.columns(2)
    with left:
        chart_card("subject_avg", "Subject-wise average marks", charts.subject_average_chart(subjects))
        chart_card("histogram", "Student performance distribution",
                   charts.score_histogram(results["Average"]))
    with right:
        chart_card("pie", "Grade distribution",
                   charts.grade_pie_chart(analysis.grade_distribution(results)))
        chart_card("top10", "Top 10 students",
                   charts.top_students_chart(analysis.top_students(results)))
    chart_card("comparison", "Subject-wise performance comparison",
               charts.subject_comparison_chart(subjects))


def upload_page(error):
    header("Upload Dataset", "Analyse your own CSV file, or explore the built-in sample")
    with card("upload", "Choose a CSV file"):
        uploaded = st.file_uploader("Student marks CSV (max 5 MB)", type=["csv"],
                                    key=f"uploader_{state.upload_key}")
        if uploaded is not None and uploaded.getvalue() != state.file_bytes:
            state.file_bytes, state.file_name = uploaded.getvalue(), uploaded.name
            st.rerun()
        if error:
            st.error(f"**{state.file_name}** cannot be used. {error}")
        elif state.file_bytes is not None:
            st.success(f"**{state.file_name}** passed validation and is now in use.")
        else:
            st.info("The sample dataset is currently in use.")
        left, right = st.columns(2)
        left.download_button("Download sample CSV", SAMPLE_PATH.read_bytes(),
                             "sample_students.csv", "text/csv", width="stretch")
        right.button("Use sample dataset", on_click=use_sample, width="stretch")
    with card("format", "Required format"):
        st.code(",".join(REQUIRED_COLUMNS) + "\nSTU001,Asha Kumar,78,82,,91,74", language="text")
        st.markdown("Marks must be numbers from 0 to 100. Leave a cell blank when a mark is missing. "
                    "Extra columns are ignored.")


def overview_page(raw, cleaned, report):
    header("Data Overview", "Inspect data quality and choose how to clean it")
    duplicates = cleaning.duplicate_rows(raw)
    kpi_cards([
        ("Original rows", f"{len(raw)}", "never modified"),
        ("Missing values", f"{int(raw[SUBJECTS].isna().sum().sum())}", "original file, copies included"),
        ("Duplicate records", f"{int(raw.duplicated().sum())}", "extra copies"),
        ("Cleaned rows", f"{len(cleaned)}", "used for analysis"),
    ])
    with card("settings", "Cleaning options"):
        left, right = st.columns([2, 1])
        with left:
            setting_widget(st.selectbox, "Missing marks", "method",
                           options=list(cleaning.MISSING_METHODS),
                           format_func=cleaning.MISSING_METHODS.get)
        with right:
            setting_widget(st.checkbox, "Remove duplicate records", "remove_duplicates")
        st.caption(f"Applied to a copy: {report['values_filled']} value(s) filled, "
                   f"{report['rows_dropped']} student(s) with gaps removed, "
                   f"{report['duplicates_removed']} duplicate(s) removed.")
    conflicts = cleaning.conflicting_ids(raw)
    if conflicts:
        st.warning("These Student IDs have differing records. Both are kept, so please check the "
                   f"source file: {', '.join(conflicts[:10])}")
    left, right = st.columns(2)
    with left, card("missing", "Missing-value counts"):
        table(cleaning.missing_counts(raw))
    with right, card("dupes", "Duplicate records"):
        if duplicates.empty:
            st.success("No duplicate records found.")
        else:
            table(duplicates)
    with card("preview", "Data preview"):
        clean_tab, raw_tab = st.tabs(["Cleaned dataset", "Original dataset"])
        with clean_tab:
            table(cleaned)
            st.download_button("Download cleaned CSV", analysis.safe_csv(cleaned),
                               "cleaned_students.csv", "text/csv")
        with raw_tab:
            table(raw)


def performance_page(results, summary, subjects):
    header("Performance Analysis", "Student-wise and subject-wise results")
    kpi_cards([
        ("Pass Percentage", f"{summary['pass_percentage']:.1f}%", f"{summary['passed']} students"),
        ("Fail Percentage", f"{summary['fail_percentage']:.1f}%", f"{summary['failed']} students"),
        ("Median Average", f"{summary['median_average']:.2f}", "middle student"),
        ("Standard Deviation", f"{summary['std_dev']:.2f}", "spread of averages"),
    ])
    with card("subjects", "Subject statistics"):
        table(subjects)
    chart_card("boxplot", "Spread of marks by subject", charts.subject_boxplot(results, subjects))
    left, right = st.columns(2)
    columns = ["Student ID", "Student Name", "Average", "Grade"]
    with left, card("high", "Highest performers"):
        table(analysis.top_students(results)[columns])
    with right, card("low", "Lowest performers"):
        table(analysis.bottom_students(results)[columns])
    with card("all", "All students"):
        query = st.text_input("Search by name or ID").strip()
        shown = results
        if query:
            found = (results["Student Name"].str.contains(query, case=False, regex=False)
                     | results["Student ID"].str.contains(query, case=False, regex=False))
            shown = results[found]
        st.caption(f"Showing {len(shown)} of {len(results)} students")
        table(shown)


def grade_page(results):
    header("Grade Distribution", "Adjust grading rules and see the effect immediately")
    with card("rules", "Grading rules"):
        st.caption("Minimum average for each grade. Anything below the E minimum is an F.")
        columns = st.columns(len(DEFAULT_THRESHOLDS) + 1)
        entered = {}
        for column, grade in zip(columns, DEFAULT_THRESHOLDS):
            entered[grade] = column.number_input(
                f"{grade} minimum", 0, 100, int(state.thresholds[grade]), key=f"cut_{grade}")
        pass_mark = columns[-1].number_input("Pass mark", 0, 100, int(state.pass_mark), key="cut_pass")
        apply_column, reset_column = st.columns(2)
        if apply_column.button("Apply rules", type="primary", width="stretch"):
            try:
                validate_thresholds(entered)
            except ValueError as error:
                st.error(str(error))
            else:
                state.thresholds, state.pass_mark = entered, pass_mark
                st.rerun()

        def reset():
            state.thresholds = dict(DEFAULT_THRESHOLDS)
            state.pass_mark = analysis.DEFAULT_PASS_MARK
            for grade, value in DEFAULT_THRESHOLDS.items():
                state[f"cut_{grade}"] = value
            state["cut_pass"] = analysis.DEFAULT_PASS_MARK

        reset_column.button("Reset to defaults", on_click=reset, width="stretch")

    distribution = analysis.grade_distribution(results)
    left, right = st.columns(2)
    with left:
        chart_card("grade_pie", "Share of students by grade", charts.grade_pie_chart(distribution))
    with right, card("grade_table", "Grade counts"):
        counts = distribution.rename_axis("Grade").reset_index(name="Students")
        counts["Percentage"] = (counts["Students"] / max(counts["Students"].sum(), 1) * 100).round(1)
        table(counts)
    with card("grade_list", "Students in a grade"):
        grade = st.selectbox("Grade", distribution.index)
        table(results[results["Grade"] == grade][["Student ID", "Student Name", "Average", "Result"]])


def insights_page(results, report):
    header("Insights & Reports", "Findings calculated from the current data")
    boxes = "".join(f"<div class='insight'><h4>{escape(title)}</h4><p>{escape(text)}</p></div>"
                    for title, text in analysis.generate_insights(results, state.pass_mark))
    st.markdown(f"<div class='insight-grid'>{boxes}</div>", unsafe_allow_html=True)
    with card("improve", "Students requiring academic improvement"):
        weak = analysis.needs_improvement(results)
        if weak.empty:
            st.success("No student is below the pass mark.")
        else:
            table(weak[["Student ID", "Student Name", "Average", "Result", "Subjects Below Pass Mark"]])
    with card("downloads", "Download reports"):
        left, right = st.columns(2)
        left.download_button("Analysed dataset (CSV)", analysis.safe_csv(results),
                             "analyzed_students.csv", "text/csv", type="primary", width="stretch")
        right.download_button(
            "Summary report (TXT)",
            analysis.summary_report(results, state.pass_mark, report, state.thresholds),
            "performance_summary.txt", "text/plain", width="stretch")


def about_page():
    header("About Project", "Internship Week 1: Student Performance Analytics Dashboard")
    with card("about", "What this application does"):
        st.markdown(
            "It loads student marks from CSV, checks them, handles missing values and duplicates, "
            "calculates averages and grades, draws charts and produces downloadable reports.\n\n"
            "| Library | Role |\n|---|---|\n"
            "| Pandas | Loading, cleaning and tabulating data |\n"
            "| NumPy | Grading and statistics |\n"
            "| Matplotlib | All charts |\n"
            "| Streamlit | Web interface |")


# ---------- app ----------
with st.sidebar:
    st.markdown("<div class='brand'><div class='logo'>EM</div><div><b>EduMetrics</b>"
                "<span>Student Performance Analytics</span></div></div>", unsafe_allow_html=True)
    page = st.radio("Navigation", PAGES, label_visibility="collapsed", key="page")
    source_slot = st.empty()

raw, error = None, None
try:
    raw = load_dataset(state.file_bytes if state.file_bytes is not None else SAMPLE_PATH)
except (DatasetError, OSError) as problem:
    error = str(problem)

source_slot.markdown(
    f"<div class='source'>Current file<b>{escape(state.file_name)}</b>"
    f"{'Needs attention' if error else 'Ready'}</div>", unsafe_allow_html=True)

if page == "Upload Dataset":
    upload_page(error)
elif page == "About Project":
    about_page()
elif error:
    header(page, "The current file cannot be analysed")
    st.error(f"{error} Open **Upload Dataset** to choose another file.")
else:
    cleaned, report = cleaning.clean_dataset(raw, state.method, state.remove_duplicates)
    results = analysis.analyze_students(cleaned, state.thresholds, state.pass_mark)
    try:
        summary = analysis.class_summary(results)
    except ValueError as problem:
        summary = None
        if page != "Data Overview":
            header(page, "Nothing to analyse")
            st.error(f"{problem} Change the options in **Data Overview**.")
    if page == "Data Overview":
        overview_page(raw, cleaned, report)
    elif summary:
        subjects = analysis.subject_summary(results, state.pass_mark)
        if page == "Dashboard":
            dashboard_page(results, summary, subjects)
        elif page == "Performance Analysis":
            performance_page(results, summary, subjects)
        elif page == "Grade Distribution":
            grade_page(results)
        else:
            insights_page(results, report)
