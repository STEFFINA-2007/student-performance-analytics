# EduMetrics: Student Performance Analytics Dashboard

## Project overview
A Streamlit web application that loads student marks from a CSV file, checks data quality,
calculates averages and grades, draws charts with Matplotlib and produces downloadable reports.
Internship Week 1 project.

## Objectives
1. Analyse student academic performance using NumPy, Pandas and Matplotlib.
2. Load student datasets from CSV files.
3. Calculate averages, grades and performance insights.
4. Identify and handle missing values.
5. Create meaningful visualisations.
6. Summarise findings and generate reports.

## Technologies used
| Technology | Where it is used |
|---|---|
| Python | All application logic |
| Pandas | `data_loader`, `data_cleaning`, `performance_analysis` |
| NumPy | `grade_calculator` (`np.select`), statistics, histogram bins |
| Matplotlib | `visualizations` (every chart) |
| Streamlit | `app.py` (interface, upload, downloads) |
| CSV | Input dataset and exported results |

## Features
- CSV upload with validation and clear error messages; downloadable sample file.
- Missing-value counts with five handling methods: median, mean, zero, remove, or keep blank.
- Duplicate detection and removal, plus a warning for one ID with differing records.
- The original data is never modified; cleaning works on a copy.
- KPI cards, subject averages, grade pie, histogram, top 10, comparison chart and box plot.
- Editable grade cut-offs and pass mark.
- Calculated insights, students needing support, CSV and text report downloads.

## How results are calculated
- **Average:** mean of the five subjects, rounded to 2 decimals.
- **Grade (default minimums):** A 90, B 80, C 70, D 60, E 50, otherwise F. So 89.5 is a B.
- **Pass:** average of at least 50 (configurable). Students below the pass mark in any single
  subject are also listed under "requiring improvement".
- **Highest Score card:** best student average. The best single subject mark is shown below it.

## Project structure
```
student-performance-analytics/
├── app.py
├── requirements.txt
├── requirements-dev.txt
├── README.md
├── .gitignore
├── conftest.py
├── .streamlit/config.toml
├── assets/style.css
├── data/sample_students.csv
├── docs/screenshots/
├── modules/
│   ├── data_loader.py
│   ├── data_cleaning.py
│   ├── grade_calculator.py
│   ├── performance_analysis.py
│   └── visualizations.py
├── tests/test_project.py
└── tools/generate_sample_data.py
```

## Installation
Requires Python 3.11 or newer.

```bash
cd student-performance-analytics
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

## How to run
```bash
streamlit run app.py
```
Then open http://localhost:8501.

## Run the tests
```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

## CSV format
`Student ID, Student Name, Mathematics, Science, English, Computer Science, Social Science`
with marks from 0 to 100. Blank cells are treated as missing.

## Sample dataset
Synthetic data (not real students): 126 rows, made of 120 students, 6 duplicate records and
14 students with one missing mark. Regenerate with `python tools/generate_sample_data.py`.

## Screenshots
![Dashboard](docs/screenshots/dashboard.png)
![Data Overview](docs/screenshots/data_overview.png)
![Performance Analysis](docs/screenshots/performance.png)
![Grade Distribution](docs/screenshots/grades.png)
![Insights and Reports](docs/screenshots/insights.png)

## Future enhancements
- Per-subject pass marks and weighted averages.
- Term-to-term progress comparison.
- PDF report export.
- Support for any set of subject columns.
