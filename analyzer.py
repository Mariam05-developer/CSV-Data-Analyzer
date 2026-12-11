"""CSV loading, statistics, and missing-value detection (no UI code here)."""

import csv
import io

import pandas as pd

DELIMITERS = ",;\t|"
STATS = ["count", "missing", "total", "average", "minimum", "maximum"]


# Long free-text cells are legitimate; the csv module's default caps them at 128 KB.
csv.field_size_limit(2**31 - 1)


class CSVError(ValueError):
    """The file cannot be analyzed; the message is safe to show to the user."""


def _decode(data: bytes) -> str:
    # UTF-16 is what Excel writes for "Unicode Text"; it always starts with a BOM.
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        encodings = ["utf-16"]
    else:
        encodings = ["utf-8-sig", "cp1252"]
    for encoding in encodings:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CSVError("Could not read the file's text encoding. Save it as UTF-8 and retry.")


def _detect_delimiter(text: str) -> str:
    # Sniff the header only: free text further down can mislead the sniffer.
    header = text.lstrip("\r\n").split("\n", 1)[0]
    try:
        return csv.Sniffer().sniff(header, delimiters=DELIMITERS).delimiter
    except csv.Error:
        return ","  # single-column files have no delimiter to find


def _check_row_widths(text: str, delimiter: str) -> None:
    """Reject rows with data beyond the last header column.

    pandas would otherwise shift or drop those values without saying so. Empty
    extras (a trailing delimiter) are harmless.
    """
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, skipinitialspace=True)
    width = None
    try:
        for row in reader:
            if width is None:
                width = len(row) or None  # skip blank lines before the header
            elif any(cell.strip() for cell in row[width:]):
                raise CSVError(
                    f"Line {reader.line_num} has more fields than the header. Check the delimiters."
                )
    except csv.Error as exc:
        raise CSVError(f"Could not parse the file: {exc}") from exc


def load_csv(data: bytes) -> pd.DataFrame:
    """Parse the raw bytes of a CSV file into a DataFrame."""
    text = _decode(data)
    if not text.strip():
        raise CSVError("The file is empty.")
    delimiter = _detect_delimiter(text)
    _check_row_widths(text, delimiter)
    try:
        df = pd.read_csv(
            io.StringIO(text), sep=delimiter, skipinitialspace=True, index_col=False
        )
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise CSVError(f"Could not parse the file: {exc}") from exc
    if df.empty:
        raise CSVError("The file has a header row but no data.")

    # Treat whitespace-only cells as missing.
    for name in df.columns:
        column = df[name]
        if pd.api.types.is_numeric_dtype(column):
            continue
        blank = column.astype("string").str.strip().eq("").fillna(False).astype(bool)
        if blank.any():
            column = column.mask(blank)
            try:
                column = pd.to_numeric(column)
            except (ValueError, TypeError):
                pass
            df[name] = column
    return df


def numeric_columns(df: pd.DataFrame) -> list[str]:
    """Columns that can be summed and averaged (booleans excluded)."""
    return [
        name
        for name in df.columns
        if pd.api.types.is_numeric_dtype(df[name])
        and not pd.api.types.is_bool_dtype(df[name])
    ]


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """One row of statistics per numeric column. Missing values are skipped."""
    rows = {}
    for name in numeric_columns(df):
        column = df[name]
        rows[name] = {
            "count": int(column.count()),
            "missing": int(column.isna().sum()),
            # min_count=1: an all-missing column has no total, rather than 0.
            "total": column.sum(min_count=1),
            "average": column.mean(),
            "minimum": column.min(),
            "maximum": column.max(),
        }
    return pd.DataFrame.from_dict(rows, orient="index", columns=STATS)


def missing_report(df: pd.DataFrame) -> pd.DataFrame:
    """Columns that have gaps, worst first."""
    counts = df.isna().sum()
    counts = counts[counts > 0].sort_values(ascending=False, kind="stable")
    return pd.DataFrame({"missing": counts, "percent": (counts / len(df) * 100).round(1)})


def rows_with_missing(df: pd.DataFrame) -> pd.DataFrame:
    """The rows that contain at least one gap, numbered from the first data row."""
    rows = df[df.isna().any(axis=1)]
    rows.index = rows.index + 1
    return rows


def date_columns(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Text columns that are mostly dates, already converted."""
    found = {}
    for name in df.columns:
        column = df[name]
        if pd.api.types.is_numeric_dtype(column):
            continue
        values = column.dropna().astype(str)
        # Require digits plus a separator so words like "May" are not dates.
        if values.empty or not values.str.contains(r"\d+[-/ .]\w+", regex=True).mean() >= 0.9:
            continue
        # One format is inferred for the whole column, so day and month never
        # swap between rows.
        parsed = pd.to_datetime(column, errors="coerce")
        if parsed.notna().sum() >= 0.9 * len(values):
            found[name] = parsed
    return found


def group_by(df: pd.DataFrame, category: str, value: str, how: str) -> pd.Series:
    """Aggregate `value` per `category`; how is total/average/minimum/maximum."""
    grouped = df.groupby(category)[value]
    if how == "total":
        result = grouped.sum(min_count=1)
    else:
        result = grouped.agg({"average": "mean", "minimum": "min", "maximum": "max"}[how])
    return result.dropna().sort_values(ascending=False)
