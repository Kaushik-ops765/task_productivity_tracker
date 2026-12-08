"""Console menu (the user interface of the application)."""
from datetime import date

from . import analysis, storage, visualize
from .config import CATEGORIES, PRIORITIES, STATUSES, CHART_DIR
from .exceptions import TrackerError, ValidationError
from .manager import TaskManager, format_table
from . import validators as v

MENU = """
==================== TASK & PRODUCTIVITY TRACKER ====================
  1. Add task                 6. Delete task
  2. View all tasks           7. Productivity summary
  3. Search / filter tasks    8. Generate charts
  4. Update task              9. Export backup (JSON)
  5. Mark task complete       0. Exit
======================================================================"""


def ask(prompt, validator, default=None, optional=False):
    """Keep asking until the input passes `validator` (the validation loop)."""
    while True:
        shown = f"{prompt} [{default}]: " if default not in (None, "") else f"{prompt}: "
        text = input(shown).strip()
        if not text:
            if default not in (None, ""):
                text = str(default)
            elif optional:
                return None
        try:
            return validator(text)
        except ValidationError as exc:
            print(f"  ! {exc}")


def _choice(options, label):
    return lambda value: v.validate_choice(value, options, label)


def add_flow(manager):
    print("\n-- Add a new task --")
    today = manager.today.isoformat()
    raw = {
        "title": ask("Title", v.validate_title),
        "description": ask("Description (optional)", v.validate_description, optional=True) or "",
        "category": ask(f"Category ({'/'.join(CATEGORIES)})", _choice(CATEGORIES, "Category")),
        "priority": ask(f"Priority ({'/'.join(PRIORITIES)})", _choice(PRIORITIES, "Priority"), default="Medium"),
        "due_date": ask("Due date (YYYY-MM-DD)", lambda x: v.validate_date(x, "Due date")),
        "estimated_minutes": ask("Estimated minutes", lambda x: str(v.validate_minutes(x, "Estimated time", 5, 1440))),
        "created_date": today,
    }
    try:
        task = manager.add_task(**raw)
        print(f"  Saved task #{task.task_id}: {task.title}")
    except ValidationError as exc:           # cross-field problems, e.g. due before created
        print(f"  ! Could not add task: {exc}")


def view_flow(manager):
    print("\n-- All tasks (highest priority score first) --")
    print(format_table(manager.sorted_by_priority(), manager.today))


def search_flow(manager):
    print("\n-- Search / filter (press Enter to skip a filter) --")
    keyword = input("Keyword in title/description: ").strip()
    filters = {}
    for key, options, label in (("category", CATEGORIES, "Category"),
                                ("priority", PRIORITIES, "Priority"),
                                ("status", STATUSES, "Status")):
        value = ask(f"{label} ({'/'.join(options)})", _choice(options, label), optional=True)
        filters[key] = value or ""
    overdue = input("Only overdue tasks? (y/N): ").strip().lower() == "y"
    results = manager.search(keyword=keyword, overdue_only=overdue, **filters)
    print(format_table(manager.sorted_by_priority(results), manager.today))


def _ask_task_id(manager, prompt="Task ID"):
    while True:
        try:
            return manager.get(input(f"{prompt}: ").strip())
        except TrackerError as exc:
            print(f"  ! {exc}")
            if input("  Try again? (Y/n): ").strip().lower() == "n":
                return None


def update_flow(manager):
    print("\n-- Update a task (press Enter to keep the current value) --")
    task = _ask_task_id(manager)
    if not task:
        return
    print(format_table([task]))
    changes = {
        "title": ask("Title", v.validate_title, default=task.title),
        "category": ask("Category", _choice(CATEGORIES, "Category"), default=task.category),
        "priority": ask("Priority", _choice(PRIORITIES, "Priority"), default=task.priority),
        "status": ask("Status", _choice(STATUSES, "Status"), default=task.status),
        "due_date": ask("Due date", lambda x: v.validate_date(x, "Due date"), default=task.due_date),
        "estimated_minutes": ask("Estimated minutes", lambda x: str(v.validate_minutes(x, "Estimated time", 5, 1440)),
                                 default=task.estimated_minutes),
    }
    if changes["status"] == "Completed":
        changes["actual_minutes"] = ask("Actual minutes", lambda x: str(v.validate_minutes(x, "Actual time", 0, 1440)),
                                        default=task.actual_minutes)
    try:
        new = manager.update_task(task.task_id, **changes)
        print(f"  Updated task #{new.task_id}.")
    except ValidationError as exc:
        print(f"  ! Update rejected: {exc}")


def complete_flow(manager):
    print("\n-- Mark a task complete --")
    task = _ask_task_id(manager)
    if not task:
        return
    actual = ask("Actual minutes spent", lambda x: str(v.validate_minutes(x, "Actual time", 0, 1440)), default=0)
    try:
        manager.complete_task(task.task_id, actual)
        print(f"  Task #{task.task_id} marked completed on {manager.today}.")
    except ValidationError as exc:
        print(f"  ! {exc}")


def delete_flow(manager):
    print("\n-- Delete a task --")
    task = _ask_task_id(manager)
    if not task:
        return
    print(format_table([task]))
    if input("  Delete this task permanently? (y/N): ").strip().lower() == "y":
        manager.delete_task(task.task_id)
        print("  Deleted.")
    else:
        print("  Cancelled - nothing was deleted.")


def summary_flow(manager):
    print_report(manager.path, manager.today)


def print_report(path, today):
    df = analysis.load_dataframe(path)
    s = analysis.overall_summary(df, today)
    print("\n=========== PRODUCTIVITY SUMMARY ===========")
    for key, value in s.items():
        print(f"  {key.replace('_', ' ').title():<26}{value}")
    print("\n--- By category ---")
    print(analysis.category_summary(df).to_string())
    print("\n--- Priority vs status ---")
    print(analysis.priority_status_table(df).to_string())
    print("\n--- Weekly trend ---")
    print(analysis.weekly_trend(df).to_string())
    print("\n--- Insights ---")
    for note in analysis.generate_insights(df, today):
        print(f"  * {note}")


def charts_flow(manager):
    df = analysis.load_dataframe(manager.path)
    for path in visualize.generate_all(df, CHART_DIR):
        print(f"  saved {path}")


def export_flow(manager):
    out = storage.export_json("data/tasks_backup.json", manager.tasks)
    print(f"  Exported {len(manager.tasks)} tasks to {out}")


ACTIONS = {"1": add_flow, "2": view_flow, "3": search_flow, "4": update_flow, "5": complete_flow,
           "6": delete_flow, "7": summary_flow, "8": charts_flow, "9": export_flow}


def run_menu(data_file, today=None):
    try:
        manager = TaskManager(data_file, today or date.today())
    except TrackerError as exc:
        print(f"Cannot start: {exc}")
        return 1
    for warning in manager.load_warnings:
        print(f"  warning: {warning}")
    while True:
        print(MENU)
        try:
            choice = input("Choose an option (0-9): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return 0
        if choice == "0":
            print("Goodbye! All changes are already saved.")
            return 0
        action = ACTIONS.get(choice)
        if action is None:
            print("  ! Please enter a number from 0 to 9.")
            continue
        try:
            action(manager)
        except (EOFError, KeyboardInterrupt):
            print("\nInput closed - returning to exit.")
            return 0
        except TrackerError as exc:               # last safety net: never crash the menu
            print(f"  ! {exc}")
