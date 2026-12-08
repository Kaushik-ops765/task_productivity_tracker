"""Phase 3 - charts (saved as PNG files)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")            # no window needed; works on any machine
import matplotlib.pyplot as plt

from . import analysis

COLORS = {"blue": "#2F6DB5", "green": "#3A9D5D", "orange": "#E08A1E",
          "grey": "#8A8F98", "red": "#C8473D"}


def _finish(fig, ax, path, title, xlabel, ylabel):
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return path


def weekly_trend_chart(df, out_dir):
    trend = analysis.weekly_trend(df)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = range(len(trend))
    width = 0.38
    ax.bar([i - width / 2 for i in x], trend["created"], width, label="Created", color=COLORS["grey"])
    ax.bar([i + width / 2 for i in x], trend["completed"], width, label="Completed", color=COLORS["green"])
    ax.plot([i + width / 2 for i in x], trend["completed"], color=COLORS["blue"], marker="o", linewidth=1.5, label="Completion trend")
    ax.set_xticks(list(x))
    ax.set_xticklabels([d.strftime("%d %b") for d in trend.index], rotation=45, ha="right")
    ax.set_ylim(0, trend[["created", "completed"]].max().max() * 1.25)
    ax.legend(frameon=False, ncol=3, loc="upper left")
    return _finish(fig, ax, Path(out_dir) / "1_weekly_trend.png",
                   "Tasks created vs completed per week", "Week starting (Monday)", "Number of tasks")


def category_completion_chart(df, out_dir):
    table = analysis.category_summary(df).sort_values("completion_pct")
    fig, ax = plt.subplots(figsize=(8, 4.6))
    bars = ax.barh(table.index, table["completion_pct"], color=COLORS["blue"])
    for bar, (_, row) in zip(bars, table.iterrows()):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
                f"{row['completion_pct']}%  ({row['completed']}/{row['total']})", va="center", fontsize=9)
    ax.set_xlim(0, 120)
    ax.grid(axis="x", alpha=0.25)
    ax.grid(axis="y", visible=False)
    return _finish(fig, ax, Path(out_dir) / "2_category_completion.png",
                   "Completion rate by category", "Completion rate (%)", "Category")


def priority_status_chart(df, out_dir):
    table = analysis.priority_status_table(df)
    fig, ax = plt.subplots(figsize=(7, 4.6))
    bottom = [0] * len(table)
    palette = {"Pending": COLORS["red"], "In Progress": COLORS["orange"], "Completed": COLORS["green"]}
    for status in table.columns:
        ax.bar(table.index, table[status], bottom=bottom, label=status, color=palette[status])
        bottom = [b + v for b, v in zip(bottom, table[status])]
    ax.legend(frameon=False)
    return _finish(fig, ax, Path(out_dir) / "3_priority_status.png",
                   "Task status within each priority level", "Priority", "Number of tasks")


def estimate_vs_actual_chart(df, out_dir):
    table = analysis.category_summary(df)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = range(len(table))
    width = 0.38
    ax.bar([i - width / 2 for i in x], table["avg_est_min"], width, label="Estimated", color=COLORS["grey"])
    ax.bar([i + width / 2 for i in x], table["avg_actual_min"], width, label="Actual", color=COLORS["orange"])
    ax.set_xticks(list(x))
    ax.set_xticklabels(table.index)
    ax.legend(frameon=False)
    return _finish(fig, ax, Path(out_dir) / "4_estimate_vs_actual.png",
                   "Average estimated vs actual time (completed tasks)", "Category", "Minutes")


def weekday_chart(df, out_dir):
    days = analysis.weekday_summary(df)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    bars = ax.bar([d[:3] for d in days.index], days.values, color=COLORS["blue"])
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.15,
                int(bar.get_height()), ha="center", fontsize=9)
    return _finish(fig, ax, Path(out_dir) / "5_weekday_productivity.png",
                   "Tasks completed by day of week", "Day of week", "Tasks completed")


def generate_all(df, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    return [fn(df, out) for fn in (weekly_trend_chart, category_completion_chart,
                                   priority_status_chart, estimate_vs_actual_chart, weekday_chart)]
