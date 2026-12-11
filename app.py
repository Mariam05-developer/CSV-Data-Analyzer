"""Streamlit front end. Run with: streamlit run app.py"""

import streamlit as st

import analyzer
import charts

MAX_BARS = 15

st.set_page_config(page_title="CSV Data Analyzer", page_icon="📊", layout="wide")
st.title("CSV Data Analyzer")

uploaded = st.file_uploader("Upload a CSV file", type=["csv", "tsv", "txt"])
if uploaded is None:
    st.info("Upload a file to begin. There is a sample in `sample_data/sales.csv`.")
    st.stop()

try:
    df = analyzer.load_csv(uploaded.getvalue())
except analyzer.CSVError as error:
    st.error(str(error))
    st.stop()

summary = analyzer.summarize(df)
missing = analyzer.missing_report(df)
numeric = analyzer.numeric_columns(df)

rows_metric, columns_metric, missing_metric = st.columns(3)
rows_metric.metric("Rows", f"{len(df):,}")
columns_metric.metric("Columns", f"{len(df.columns):,}")
missing_metric.metric("Missing values", f"{int(df.isna().sum().sum()):,}")

data_tab, stats_tab, missing_tab, charts_tab = st.tabs(
    ["Data", "Statistics", "Missing values", "Charts"]
)

with data_tab:
    st.caption("First 100 rows")
    st.dataframe(df.head(100))

with stats_tab:
    if summary.empty:
        st.warning("No numeric columns found, so there is nothing to total or average.")
    else:
        st.dataframe(summary)
        st.caption("Missing values are left out of every calculation.")
        st.download_button(
            "Download statistics",
            summary.to_csv(index_label="column"),
            file_name="statistics.csv",
            mime="text/csv",
        )

with missing_tab:
    if missing.empty:
        st.success("No missing values.")
    else:
        st.pyplot(
            charts.horizontal_bars(missing["missing"], "Missing values by column", "Rows missing")
        )
        st.dataframe(missing)
        st.subheader("Rows with gaps")
        gaps = analyzer.rows_with_missing(df)
        st.caption(f"{len(gaps):,} rows; showing up to 100")
        st.dataframe(gaps.head(100))

with charts_tab:
    if not numeric:
        st.warning("Charts need at least one numeric column.")
        st.stop()

    value = st.selectbox("Numeric column", numeric)
    if df[value].isna().all():
        st.warning(f"“{value}” has no values to chart.")
        st.stop()

    st.pyplot(charts.histogram(df[value], value))

    categories = [name for name in df.columns if name not in numeric]
    dates = analyzer.date_columns(df)
    categories = [name for name in categories if name not in dates]

    if categories:
        st.subheader("Compare groups")
        left, right = st.columns(2)
        category = left.selectbox("Group by", categories)
        how = right.selectbox("Calculate", ["total", "average", "minimum", "maximum"])
        grouped = analyzer.group_by(df, category, value, how)
        if grouped.empty:
            st.info("No rows have both a group and a value.")
        else:
            title = f"{how.capitalize()} {value} by {category}"
            st.pyplot(charts.horizontal_bars(grouped.head(MAX_BARS), title, value))
            if len(grouped) > MAX_BARS:
                st.caption(f"Showing the {MAX_BARS} highest of {len(grouped):,} groups.")

    if dates:
        st.subheader("Trend")
        date_name = st.selectbox("Date column", list(dates))
        st.pyplot(charts.trend(dates[date_name], df[value], value))
