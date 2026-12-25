"""Read and validate student CSV files."""
import io

import numpy as np
import pandas as pd

SUBJECTS = ["Mathematics", "Science", "English", "Computer Science", "Social Science"]
ID_COLUMNS = ["Student ID", "Student Name"]
REQUIRED_COLUMNS = ID_COLUMNS + SUBJECTS
MIN_MARK, MAX_MARK = 0, 100
MAX_FILE_BYTES = 5 * 1024 * 1024
MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none", "-"}


class DatasetError(ValueError):
    """Raised with a user-friendly message when a file cannot be used."""


def _standard_name(column: str) -> str:
    """Make header matching ignore case, extra spaces and underscores."""
    return " ".join(str(column).replace("_", " ").split()).lower()


def _row_list(mask: pd.Series) -> str:
    """Spreadsheet row numbers (header is row 1) for the first few problem rows."""
    rows = [str(i + 2) for i in mask[mask].index[:5]]
    extra = int(mask.sum()) - len(rows)
    return ", ".join(rows) + (f" and {extra} more" if extra > 0 else "")


def load_dataset(source) -> pd.DataFrame:
    """Load a CSV (path, bytes or file object) and return a validated DataFrame.

    Missing marks are kept as NaN; they are handled later by data_cleaning.
    """
    if hasattr(source, "read"):
        raw = source.read()
    elif isinstance(source, bytes):
        raw = source
    else:
        with open(source, "rb") as handle:
            raw = handle.read()

    if not raw.strip():
        raise DatasetError("The file is empty.")
    if len(raw) > MAX_FILE_BYTES:
        raise DatasetError("The file is larger than 5 MB.")
    if b"\x00" in raw:
        raise DatasetError("This is not a plain CSV file. In Excel, use 'Save As > CSV UTF-8'.")

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise DatasetError("The file is not UTF-8 text. Save it as 'CSV UTF-8' and upload again.")

    try:
        # Read everything as text so that bad values can be reported, not guessed.
        # index_col=False stops pandas silently using the first column as an index.
        table = pd.read_csv(io.StringIO(text), header=None, dtype=str,
                            keep_default_na=False, skip_blank_lines=True)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise DatasetError(f"The CSV could not be read: {error}")

    headers = [str(value).strip() for value in table.iloc[0]]
    df = table.iloc[1:].reset_index(drop=True)

    lookup = {_standard_name(name): name for name in REQUIRED_COLUMNS}
    renamed = [lookup.get(_standard_name(name), name) for name in headers]
    repeated = sorted({name for name in renamed if renamed.count(name) > 1})
    if repeated:
        raise DatasetError(f"These column names appear more than once: {', '.join(repeated)}.")
    df.columns = renamed

    missing = [name for name in REQUIRED_COLUMNS if name not in df.columns]
    if missing:
        raise DatasetError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected: {', '.join(REQUIRED_COLUMNS)}."
        )
    if df.empty:
        raise DatasetError("The file has headings but no student rows.")

    df = df[REQUIRED_COLUMNS].copy()  # extra columns are ignored
    for column in ID_COLUMNS:
        df[column] = df[column].fillna("").str.strip()
        blank = df[column] == ""
        if blank.any():
            raise DatasetError(f"'{column}' is blank in row(s) {_row_list(blank)}.")

    for subject in SUBJECTS:
        values = df[subject].fillna("").str.strip()
        is_missing = values.str.lower().isin(MISSING_TOKENS)
        numbers = pd.to_numeric(values.where(~is_missing), errors="coerce")

        not_numeric = numbers.isna() & ~is_missing
        if not_numeric.any():
            raise DatasetError(
                f"'{subject}' has non-numeric marks in row(s) {_row_list(not_numeric)}. "
                "Leave a cell blank if the mark is missing."
            )
        out_of_range = numbers.notna() & ~numbers.between(MIN_MARK, MAX_MARK)
        if out_of_range.any():
            raise DatasetError(
                f"'{subject}' has marks outside {MIN_MARK}-{MAX_MARK} in row(s) {_row_list(out_of_range)}."
            )
        df[subject] = numbers.astype(np.float64)

    return df
