from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import analyzer
import charts

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = (ROOT / "sample_data" / "sales.csv").read_bytes()


def load(text: str) -> pd.DataFrame:
    return analyzer.load_csv(text.encode())


def test_statistics_skip_missing_values():
    stats = analyzer.summarize(load("a,b\n1,x\n,y\n5,z\n")).loc["a"]
    assert (stats["count"], stats["missing"]) == (2, 1)
    assert (stats["total"], stats["average"]) == (6, 3)
    assert (stats["minimum"], stats["maximum"]) == (1, 5)


def test_all_missing_column_has_no_total():
    stats = analyzer.summarize(load("a,b\n,1\n,2\n")).loc["a"]
    assert pd.isna(stats["total"])


def test_missing_markers_and_blank_cells_are_detected():
    df = load('a,b\n1,x\nN/A,"   "\n3,\n')
    report = analyzer.missing_report(df)
    assert report["missing"].to_dict() == {"b": 2, "a": 1}
    assert list(analyzer.rows_with_missing(df).index) == [2, 3]


def test_blank_cells_do_not_turn_numbers_into_text():
    df = load('a,b\n1,x\n"  ",y\n3,z\n')
    assert analyzer.numeric_columns(df) == ["a"]


def test_booleans_are_not_numeric():
    assert analyzer.numeric_columns(load("flag,n\nTrue,1\nFalse,2\n")) == ["n"]


@pytest.mark.parametrize("delimiter", [";", "\t", "|"])
def test_other_delimiters(delimiter):
    df = load(f"a{delimiter}b\n1{delimiter}2\n")
    assert list(df.columns) == ["a", "b"]


def test_trailing_delimiters_keep_columns_aligned():
    df = load("a,b\n1,2,\n3,4,\n")
    assert df.to_dict("list") == {"a": [1, 3], "b": [2, 4]}


def test_single_column_file():
    assert list(load("name\nalpha\nbeta\n").columns) == ["name"]


@pytest.mark.parametrize("encoding", ["utf-8-sig", "cp1252", "utf-16"])
def test_encodings(encoding):
    df = analyzer.load_csv("city,n\nZürich,1\n".encode(encoding))
    assert list(df.columns) == ["city", "n"]
    assert df["city"][0] == "Zürich"


@pytest.mark.parametrize("text", ["", "   \n", "a,b\n", "a,b\n1,2,3\n4,5,6\n", "a,b\n1,2\n3,4,5\n", 'a\n"open\n'])
def test_bad_files_raise_a_readable_error(text):
    with pytest.raises(analyzer.CSVError):
        load(text)


def test_dates_are_found_but_words_are_not():
    df = load("when,month,n\n2026-01-01,May,1\n2026-02-01,June,2\n")
    assert list(analyzer.date_columns(df)) == ["when"]


def test_group_by():
    df = load("g,v\na,1\nb,10\na,3\nc,\n")
    assert analyzer.group_by(df, "g", "v", "total").to_dict() == {"b": 10, "a": 4}
    assert analyzer.group_by(df, "g", "v", "average").to_dict() == {"b": 10, "a": 2}


def test_charts_render_with_awkward_names(tmp_path):
    values = pd.Series([1.0, 2.0, 3.0], index=["$a$", "b" * 80, "$\\bad{"])
    dates = pd.to_datetime(pd.Series(["2026-01-01", "2026-01-01", "2026-01-02"]))
    figures = [
        charts.histogram(values, "cost ($) vs $"),
        charts.horizontal_bars(values, "$x$ by $\\bad{", "$"),
        charts.trend(dates, values.reset_index(drop=True), "$\\bad{$"),
    ]
    for number, figure in enumerate(figures):
        figure.savefig(tmp_path / f"{number}.png")


def run_app(data: bytes) -> AppTest:
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.file_uploader[0].upload("data.csv", data, "text/csv").run()
    return app


def test_app_analyzes_the_sample():
    app = run_app(SAMPLE)
    assert not app.exception
    assert [m.value for m in app.metric] == ["24", "6", "7"]


@pytest.mark.parametrize("data", [b"", b"name\nalpha\n", b"a,b\n,x\n"])
def test_app_handles_awkward_files(data):
    assert not run_app(data).exception
