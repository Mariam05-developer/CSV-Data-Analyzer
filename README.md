# CSV Data Analyzer

Upload a CSV file and get summary statistics, a missing-value report, and charts.
Built with Python, pandas, matplotlib, and Streamlit.

## Features

- **Upload** CSV, TSV, or delimited text; comma, semicolon, tab, and pipe are detected.
- **Statistics** per numeric column: count, missing, total, average, minimum, maximum.
- **Missing values**: counts and percentages per column, plus the affected rows.
- **Charts**: distribution histogram, group comparison, and trend over a date column.
- **Export** the statistics as a CSV.

## Run it

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python -m streamlit run app.py
```

Then open http://localhost:8501 and upload `sample_data/sales.csv`.

## Test it

```powershell
.venv\Scripts\python -m pytest
```

## Layout

| File | Purpose |
| --- | --- |
| `analyzer.py` | Loading, cleaning, and statistics (pandas) |
| `charts.py` | Charts (matplotlib) |
| `app.py` | Web interface (Streamlit) |
| `tests/` | Unit tests and app tests |

## Limitations

- Numbers written with thousands separators, currency symbols, or decimal commas
  (`1,200`, `$5`, `3,5`) are treated as text rather than guessed at.
- Ambiguous dates such as `01/02/2026` are read month-first. Use `YYYY-MM-DD` to avoid doubt.
- Files are loaded into memory; Streamlit's default upload limit is 200 MB.
