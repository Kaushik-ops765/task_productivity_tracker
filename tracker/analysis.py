"""Phase 3 - productivity analysis with Pandas."""
from datetime import date

import pandas as pd

from .exceptions import AnalysisError, StorageError

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load_dataframe(path):
    try:
        df = pd.read_csv(path)
    except FileNotFoundError:
        raise StorageError(f"Data file '{path}' not found.")
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise StorageError(f"Cannot parse '{path}': {exc}")
    except pd.errors.EmptyDataError:
        raise AnalysisError("The data file is empty - add some tasks first.")
    if df.empty:
        raise AnalysisError("There are no tasks to analyse - add some tasks first.")
    for col in ("created_date", "due_date", "completed_date"):
        df[col] = pd.to_datetime(df[col], errors="coerce")
    df["estimated_minutes"] = pd.to_numeric(df["estimated_minutes"], errors="coerce")
    df["actual_minutes"] = pd.to_numeric(df["actual_minutes"], errors="coerce").fillna(0)
    return df


def _done(df):
    return df[df["status"] == "Completed"]


def overdue_mask(df, today):
    return (df["status"] != "Completed") & (df["due_date"] < pd.Timestamp(today))


def overall_summary(df, today=None):
    today = today or date.today()
    done = _done(df)
    timed = done[done["actual_minutes"] > 0]
    on_time = done[done["completed_date"] <= done["due_date"]]
    summary = {
        "total_tasks": len(df),
        "completed": len(done),
        "in_progress": int((df["status"] == "In Progress").sum()),
        "pending": int((df["status"] == "Pending").sum()),
        "completion_rate_pct": round(100 * len(done) / len(df), 1),
        "overdue": int(overdue_mask(df, today).sum()),
        "on_time_rate_pct": round(100 * len(on_time) / len(done), 1) if len(done) else 0.0,
        "avg_estimated_min": round(float(timed["estimated_minutes"].mean()), 1) if len(timed) else 0.0,
        "avg_actual_min": round(float(timed["actual_minutes"].mean()), 1) if len(timed) else 0.0,
        "total_hours_logged": round(float(timed["actual_minutes"].sum()) / 60, 1),
        "longest_streak_days": longest_streak(df),
    }
    return summary


def category_summary(df):
    done = _done(df)
    timed = done[done["actual_minutes"] > 0]
    table = pd.DataFrame({
        "total": df.groupby("category").size(),
        "completed": done.groupby("category").size(),
    }).fillna(0).astype(int)
    table["completion_pct"] = (100 * table["completed"] / table["total"]).round(1)
    table["avg_est_min"] = timed.groupby("category")["estimated_minutes"].mean().round(1)
    table["avg_actual_min"] = timed.groupby("category")["actual_minutes"].mean().round(1)
    return table.fillna(0).sort_values("completion_pct", ascending=False)


def priority_status_table(df):
    table = pd.crosstab(df["priority"], df["status"])
    for status in ("Pending", "In Progress", "Completed"):
        if status not in table:
            table[status] = 0
    return table.reindex(["High", "Medium", "Low"]).fillna(0).astype(int)[["Pending", "In Progress", "Completed"]]


def weekly_trend(df):
    """Tasks created and completed per week (weeks start on Monday)."""
    created = df["created_date"].dt.to_period("W-SUN").dt.start_time.value_counts()
    completed = (_done(df)["completed_date"].dropna()
                 .dt.to_period("W-SUN").dt.start_time.value_counts())
    trend = pd.DataFrame({"created": created, "completed": completed}).fillna(0).astype(int)
    full_range = pd.date_range(trend.index.min(), trend.index.max(), freq="7D")
    trend = trend.reindex(full_range, fill_value=0)
    trend["cumulative_completed"] = trend["completed"].cumsum()
    trend.index.name = "week_start"
    return trend


def weekday_summary(df):
    days = _done(df)["completed_date"].dropna().dt.day_name().value_counts()
    return days.reindex(WEEKDAYS, fill_value=0)


def longest_streak(df):
    days = sorted(set(_done(df)["completed_date"].dropna().dt.normalize()))
    best = run = 0
    previous = None
    for day in days:
        run = run + 1 if previous is not None and (day - previous).days == 1 else 1
        best = max(best, run)
        previous = day
    return best


def generate_insights(df, today=None):
    """Plain-English findings derived from the numbers."""
    today = today or date.today()
    s = overall_summary(df, today)
    cat = category_summary(df)
    cat = cat[cat["total"] >= 3]
    notes = [f"You completed {s['completed']} of {s['total_tasks']} tasks "
             f"({s['completion_rate_pct']}%), and {s['on_time_rate_pct']}% of those were finished on or before the due date."]
    if len(cat) >= 2:
        best, worst = cat.index[0], cat.index[-1]
        notes.append(f"Strongest category: {best} ({cat.loc[best, 'completion_pct']}% done). "
                     f"Weakest: {worst} ({cat.loc[worst, 'completion_pct']}%).")
    weekdays = weekday_summary(df)
    if weekdays.sum():
        notes.append(f"Most tasks are finished on {weekdays.idxmax()} ({int(weekdays.max())} tasks); "
                     f"{weekdays.idxmin()} is the quietest day ({int(weekdays.min())}).")
    if s["avg_estimated_min"] and s["avg_actual_min"]:
        gap = 100 * (s["avg_actual_min"] - s["avg_estimated_min"]) / s["avg_estimated_min"]
        direction = "longer" if gap > 0 else "shorter"
        notes.append(f"Tasks take about {abs(gap):.0f}% {direction} than estimated "
                     f"(estimate {s['avg_estimated_min']} min vs actual {s['avg_actual_min']} min).")
    overdue = df[overdue_mask(df, today)]
    if len(overdue):
        high = int((overdue["priority"] == "High").sum())
        notes.append(f"{len(overdue)} task(s) are overdue, {high} of them High priority - clear these first.")
    else:
        notes.append("No overdue tasks - good planning.")
    done = _done(df)
    this_week = int((done["completed_date"] > pd.Timestamp(today) - pd.Timedelta(days=7)).sum())
    last_week = int(((done["completed_date"] <= pd.Timestamp(today) - pd.Timedelta(days=7)) &
                     (done["completed_date"] > pd.Timestamp(today) - pd.Timedelta(days=14))).sum())
    notes.append(f"Last 7 days: {this_week} completed vs {last_week} in the 7 days before.")
    notes.append(f"Longest streak of consecutive days with at least one completed task: {s['longest_streak_days']}.")
    return notes
