"""
Chart module — generates chart images from query results using matplotlib.
"""

import io
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import date, datetime


def _has_date_column(columns: list[str], rows: list[list]) -> int | None:
    """
    Check if any column contains date values.
    Returns the column index if found, else None.
    """
    if not rows:
        return None

    for i, col_name in enumerate(columns):
        if col_name.lower() in ("date", "day", "month", "year", "period"):
            return i
        # Check if the first value looks like a date
        val = rows[0][i]
        if isinstance(val, (date, datetime)):
            return i
        if isinstance(val, str):
            try:
                datetime.fromisoformat(val)
                return i
            except (ValueError, TypeError):
                continue
    return None


def _find_numeric_columns(columns: list[str], rows: list[list]) -> list[int]:
    """Find indices of numeric columns."""
    if not rows:
        return []

    numeric_indices = []
    for i in range(len(columns)):
        val = rows[0][i]
        if isinstance(val, (int, float)):
            numeric_indices.append(i)
        elif isinstance(val, str):
            try:
                float(val)
                numeric_indices.append(i)
            except (ValueError, TypeError):
                continue
    return numeric_indices


def generate_chart(columns: list[str], rows: list[list], question: str = "") -> bytes | None:
    """
    Generate a chart image from query results.

    Returns PNG bytes if a chart can be generated, else None.
    Generates a line chart if date column exists, otherwise a bar chart.
    """
    if not rows or len(columns) < 2:
        return None

    numeric_cols = _find_numeric_columns(columns, rows)
    if not numeric_cols:
        return None

    date_col_idx = _has_date_column(columns, rows)

    # ── Style setup ────────────────────────────────────────────
    plt.style.use("seaborn-v0_8-darkgrid")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    fig.patch.set_facecolor("#1a1a2e")
    ax.set_facecolor("#16213e")

    colors = ["#00d2ff", "#ff6b6b", "#feca57", "#48dbfb", "#ff9ff3", "#54a0ff"]

    if date_col_idx is not None:
        # ── Line chart for date-based data ─────────────────────
        dates = []
        for row in rows:
            val = row[date_col_idx]
            if isinstance(val, str):
                dates.append(datetime.fromisoformat(val))
            elif isinstance(val, (date, datetime)):
                dates.append(val)
            else:
                dates.append(val)

        for color_idx, num_idx in enumerate(numeric_cols[:3]):
            values = []
            for row in rows:
                v = row[num_idx]
                values.append(float(v) if not isinstance(v, (int, float)) else v)

            ax.plot(
                dates, values,
                marker="o", linewidth=2, markersize=6,
                color=colors[color_idx % len(colors)],
                label=columns[num_idx],
            )

        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
        fig.autofmt_xdate()

    else:
        # ── Bar chart for categorical data ─────────────────────
        # Use the first non-numeric column as labels
        label_idx = None
        for i in range(len(columns)):
            if i not in numeric_cols:
                label_idx = i
                break

        if label_idx is None:
            label_idx = 0

        labels = [str(row[label_idx]) for row in rows]
        first_num_col = numeric_cols[0]
        values = []
        for row in rows:
            v = row[first_num_col]
            values.append(float(v) if not isinstance(v, (int, float)) else v)

        bars = ax.bar(labels, values, color=colors[:len(labels)], edgecolor="white", linewidth=0.5)

        # Add value labels on bars
        for bar, val in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + max(values) * 0.02,
                f"{val:,.0f}",
                ha="center", va="bottom",
                color="white", fontsize=9, fontweight="bold",
            )

    # ── Common styling ─────────────────────────────────────────
    title = question[:60] + "..." if len(question) > 60 else question
    ax.set_title(title or "Query Results", color="white", fontsize=13, fontweight="bold", pad=12)
    ax.tick_params(colors="white", labelsize=9)
    ax.spines["bottom"].set_color("#444")
    ax.spines["left"].set_color("#444")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    if len(numeric_cols) > 1 and date_col_idx is not None:
        ax.legend(facecolor="#16213e", edgecolor="#444", labelcolor="white", fontsize=9)

    plt.tight_layout()

    # ── Export to bytes ────────────────────────────────────────
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf.read()
