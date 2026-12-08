"""Entry point. One application, several modes:

    python main.py                 interactive menu (default)
    python main.py demo            scripted walkthrough on a temporary copy of the data
    python main.py report          analysis summary + insights in the console
    python main.py charts          regenerate the charts in charts/
    python main.py test            run the automated test-suite
Options: --data FILE   --today YYYY-MM-DD
"""
import argparse
import shutil
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from tracker import analysis, cli, storage, visualize
from tracker.config import DEFAULT_DATA_FILE, CHART_DIR, DATE_FMT
from tracker.exceptions import TrackerError
from tracker.manager import TaskManager, format_table


def run_demo(data_file, today):
    """Scripted walkthrough used for the output trace (works on a copy, so sample data stays intact)."""
    tmp = Path(tempfile.mkdtemp()) / "tasks.csv"
    shutil.copy(data_file, tmp)
    m = TaskManager(tmp, today)
    step = lambda text: print(f"\n>>> {text}")

    step(f"Loaded {len(m.tasks)} tasks from the CSV file")
    step("DISPLAY - top 5 tasks by priority score")
    print(format_table(m.sorted_by_priority()[:5], today))

    step("ADD - valid task")
    t = m.add_task(title="Write project report", description="Phase 5 report", category="Project",
                   priority="High", due_date="2026-12-10", estimated_minutes="90")
    print(format_table([t]))

    step("ADD - invalid inputs (each must be rejected with a clear message)")
    bad_inputs = [
        ("empty title", dict(title="  ", category="Study", priority="High", due_date="2026-12-10", estimated_minutes="30")),
        ("unknown category", dict(title="Read book", category="Fun", priority="High", due_date="2026-12-10", estimated_minutes="30")),
        ("impossible date", dict(title="Read book", category="Study", priority="High", due_date="2026-02-30", estimated_minutes="30")),
        ("due before created", dict(title="Read book", category="Study", priority="High", due_date="2026-12-01", estimated_minutes="30")),
        ("estimate = 'abc'", dict(title="Read book", category="Study", priority="High", due_date="2026-12-10", estimated_minutes="abc")),
        ("estimate below minimum (4)", dict(title="Read book", category="Study", priority="High", due_date="2026-12-10", estimated_minutes="4")),
    ]
    for label, raw in bad_inputs:
        try:
            m.add_task(**raw)
            print(f"  {label}: ACCEPTED (unexpected)")
        except TrackerError as exc:
            print(f"  {label}: rejected -> {exc}")

    step("UPDATE - change priority and status of the new task")
    print(format_table([m.update_task(t.task_id, priority="Medium", status="In Progress")]))

    step("COMPLETE - mark it completed with 100 actual minutes")
    print(format_table([m.complete_task(t.task_id, 100)]))
    print(f"  completed_date automatically set to {m.get(t.task_id).completed_date}")

    step("SEARCH - keyword 'lab' AND category 'Assignment'")
    print(format_table(m.search(keyword="lab", category="Assignment"), today))

    step("SEARCH - overdue High-priority tasks")
    print(format_table(m.search(priority="High", overdue_only=True), today))

    step("DELETE - remove the new task, then try to delete it again")
    m.delete_task(t.task_id)
    print(f"  deleted task #{t.task_id}")
    try:
        m.delete_task(t.task_id)
    except TrackerError as exc:
        print(f"  second delete rejected -> {exc}")

    step("PERSISTENCE - reload the file and count the records")
    print(f"  records after reload: {len(TaskManager(tmp, today).tasks)} (original was {len(m.tasks)})")

    step("STORAGE ERRORS - corrupt file and missing columns")
    broken = tmp.parent / "broken.csv"
    broken.write_text("task_id,title\n1,Only two columns\n")
    try:
        TaskManager(broken, today)
    except TrackerError as exc:
        print(f"  missing columns -> {exc}")
    partly = tmp.parent / "partly_bad.csv"
    shutil.copy(data_file, partly)
    with open(partly, "a", encoding="utf-8") as handle:
        handle.write("99,Bad row,,Study,High,Completed,2026-12-01,2026-12-05,,60,0\n")
    pm = TaskManager(partly, today)
    print(f"  one bad row among good ones -> loaded {len(pm.tasks)} tasks, warning: {pm.load_warnings[0]}")
    print("\nDemo finished - no crash, every error handled.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Task & Productivity Tracker")
    parser.add_argument("mode", nargs="?", default="menu",
                        choices=["menu", "demo", "report", "charts", "test"])
    parser.add_argument("--data", default=DEFAULT_DATA_FILE)
    parser.add_argument("--today", help="override today's date (YYYY-MM-DD), useful for reproducible output")
    args = parser.parse_args(argv)
    try:
        today = datetime.strptime(args.today, DATE_FMT).date() if args.today else None
    except ValueError:
        parser.error("--today must look like 2026-12-07")
    from datetime import date
    today = today or date.today()

    try:
        if args.mode == "menu":
            return cli.run_menu(args.data, today)
        if args.mode == "demo":
            run_demo(args.data, today)
        elif args.mode == "report":
            cli.print_report(args.data, today)
        elif args.mode == "charts":
            for p in visualize.generate_all(analysis.load_dataframe(args.data), CHART_DIR):
                print(f"saved {p}")
        elif args.mode == "test":
            suite = unittest.defaultTestLoader.discover("tests")
            result = unittest.TextTestRunner(verbosity=2).run(suite)
            return 0 if result.wasSuccessful() else 1
    except TrackerError as exc:
        print(f"Error: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
