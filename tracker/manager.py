"""Task management: add, update, delete, search, display. Saves after every change."""
from datetime import date, datetime

from . import storage
from .config import PRIORITY_WEIGHT, DATE_FMT
from .exceptions import TaskNotFoundError, ValidationError
from .validators import build_task, apply_update, validate_choice
from .config import CATEGORIES, PRIORITIES, STATUSES


def priority_score(task, today):
    """Priority rule: weight x 10 + urgency bonus. Completed tasks score 0."""
    if task.status == "Completed":
        return 0
    score = PRIORITY_WEIGHT[task.priority] * 10
    days_left = (datetime.strptime(task.due_date, DATE_FMT).date() - today).days
    if days_left < 0:
        score += 15          # overdue
    elif days_left <= 2:
        score += 10          # due very soon
    elif days_left <= 7:
        score += 5           # due this week
    return score


def is_overdue(task, today):
    return (task.status != "Completed"
            and datetime.strptime(task.due_date, DATE_FMT).date() < today)


class TaskManager:
    def __init__(self, path, today=None):
        self.path = path
        self.today = today or date.today()
        self.tasks, self.load_warnings = storage.load_tasks(path)

    # ---------- helpers ----------
    def _next_id(self):
        return max((t.task_id for t in self.tasks), default=0) + 1

    def _save(self):
        storage.save_tasks(self.path, self.tasks)

    def get(self, task_id):
        try:
            wanted = int(str(task_id).strip())
        except ValueError:
            raise ValidationError("Task ID must be a whole number.")
        for task in self.tasks:
            if task.task_id == wanted:
                return task
        raise TaskNotFoundError(f"No task found with ID {wanted}.")

    # ---------- CRUD ----------
    def add_task(self, **raw):
        task = build_task(self._next_id(), raw, self.today)
        self.tasks.append(task)
        self._save()
        return task

    def update_task(self, task_id, **changes):
        old = self.get(task_id)
        new = apply_update(old, changes, self.today)
        self.tasks[self.tasks.index(old)] = new
        self._save()
        return new

    def complete_task(self, task_id, actual_minutes=None):
        changes = {"status": "Completed"}
        if actual_minutes not in (None, ""):
            changes["actual_minutes"] = actual_minutes
        return self.update_task(task_id, **changes)

    def delete_task(self, task_id):
        task = self.get(task_id)
        self.tasks.remove(task)
        self._save()
        return task

    # ---------- search / display ----------
    def search(self, keyword="", category="", priority="", status="", overdue_only=False):
        """All filters are optional and combined with AND."""
        if category:
            category = validate_choice(category, CATEGORIES, "Category")
        if priority:
            priority = validate_choice(priority, PRIORITIES, "Priority")
        if status:
            status = validate_choice(status, STATUSES, "Status")
        keyword = (keyword or "").strip().lower()
        results = []
        for t in self.tasks:
            if keyword and keyword not in (t.title + " " + t.description).lower():
                continue
            if category and t.category != category:
                continue
            if priority and t.priority != priority:
                continue
            if status and t.status != status:
                continue
            if overdue_only and not is_overdue(t, self.today):
                continue
            results.append(t)
        return results

    def sorted_by_priority(self, tasks=None):
        tasks = self.tasks if tasks is None else tasks
        return sorted(tasks, key=lambda t: (-priority_score(t, self.today), t.due_date, t.task_id))


def format_table(tasks, today=None):
    """Plain-text table for the console."""
    if not tasks:
        return "  (no tasks to show)"
    header = f"{'ID':>3}  {'Title':<30} {'Category':<10} {'Priority':<8} {'Status':<11} {'Due':<10} {'Est':>4} {'Act':>4}"
    lines = [header, "-" * len(header)]
    for t in tasks:
        title = t.title if len(t.title) <= 30 else t.title[:27] + "..."
        flag = " !" if today and is_overdue(t, today) else ""
        lines.append(f"{t.task_id:>3}  {title:<30} {t.category:<10} {t.priority:<8} "
                     f"{t.status:<11} {t.due_date:<10} {t.estimated_minutes:>4} {t.actual_minutes:>4}{flag}")
    lines.append(f"\n  {len(tasks)} task(s).   '!' = overdue")
    return "\n".join(lines)
