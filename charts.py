"""Matplotlib charts. Each function returns a Figure and draws a single series."""

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

SURFACE = "#fcfcfb"
SERIES = "#2a78d6"
INK = "#0b0b0b"
MUTED = "#52514e"
GRID = "#e4e3df"


def _new_chart(title: str, grid_axis: str, height: float = 4.0):
    figure = Figure(figsize=(8, height), facecolor=SURFACE, layout="constrained")
    axes = figure.add_subplot()
    axes.set_facecolor(SURFACE)
    axes.set_title(_plain(title), loc="left", color=INK, fontsize=12)
    axes.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    axes.set_axisbelow(True)
    axes.tick_params(colors=MUTED, length=0)
    for side, spine in axes.spines.items():
        spine.set_visible(side == ("bottom" if grid_axis == "y" else "left"))
        spine.set_color(GRID)
    return figure, axes


def _plain(text) -> str:
    # Matplotlib reads text between two "$" as math; column names are not math.
    return str(text).replace("$", r"\$")


def _short(label, limit: int = 30) -> str:
    text = str(label)
    return _plain(text if len(text) <= limit else text[: limit - 1] + "…")


def histogram(values: pd.Series, name: str) -> Figure:
    figure, axes = _new_chart(f"Distribution of {name}", "y")
    values = values.dropna()
    bins = min(30, max(5, int(len(values) ** 0.5)))
    axes.hist(values, bins=bins, color=SERIES, edgecolor=SURFACE, linewidth=1.5)
    axes.set_xlabel(_plain(name), color=MUTED)
    axes.set_ylabel("Rows", color=MUTED)
    axes.yaxis.set_major_locator(MaxNLocator(integer=True))
    return figure


def horizontal_bars(values: pd.Series, title: str, value_label: str) -> Figure:
    """Bars in the order given, first at the top, each labeled with its value."""
    figure, axes = _new_chart(title, "x", height=max(2.5, 0.4 * len(values) + 1.2))
    positions = range(len(values))
    bars = axes.barh(positions, values.to_numpy(), color=SERIES, height=0.65)
    axes.set_yticks(positions, [_short(label) for label in values.index])
    axes.invert_yaxis()
    axes.bar_label(
        bars,
        labels=[f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}" for v in values],
        padding=4,
        color=INK,
        fontsize=9,
    )
    axes.margins(x=0.12)
    if (values == values.round()).all():  # no "0.2 rows" ticks for whole numbers
        axes.xaxis.set_major_locator(MaxNLocator(integer=True))
    axes.set_xlabel(_plain(value_label), color=MUTED)
    axes.xaxis.set_major_formatter(StrMethodFormatter("{x:,.10g}"))
    return figure


def trend(dates: pd.Series, values: pd.Series, name: str) -> Figure:
    """Values over time; rows that share a date are averaged."""
    data = pd.DataFrame({"date": dates, "value": values}).dropna()
    series = data.groupby("date")["value"].mean()
    repeated = len(series) < len(data)
    title = f"{'Average ' if repeated else ''}{name} over time"
    figure, axes = _new_chart(title, "y")
    marker = "o" if len(series) <= 40 else None
    axes.plot(series.index, series.to_numpy(), color=SERIES, linewidth=2,
              marker=marker, markersize=6)
    axes.set_ylabel(_plain(name), color=MUTED)
    figure.autofmt_xdate()
    return figure
