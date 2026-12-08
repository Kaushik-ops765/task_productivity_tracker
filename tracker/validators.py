"""Input validation. Every function either returns a clean value or raises ValidationError."""
from datetime import datetime, date

from .config import (CATEGORIES, PRIORITIES, STATUSES, DATE_FMT,
                     MIN_TITLE_LEN, MAX_TITLE_LEN, MAX_DESC_LEN,
                     MIN_ESTIMATE, MAX_ESTIMATE, MIN_ACTUAL, MAX_ACTUAL,
                     MIN_YEAR, MAX_YEAR)
from .exceptions import ValidationError
from .models import Task


def validate_title(value):
    text = " ".join(str(value if value is not None else "").split())
    if not text:
        raise ValidationError("Title is required.")
    if len(text) < MIN_TITLE_LEN:
        raise ValidationError(f"Title must have at least {MIN_TITLE_LEN} characters.")
    if len(text) > MAX_TITLE_LEN:
        raise ValidationError(f"Title must have at most {MAX_TITLE_LEN} characters.")
    return text


def validate_description(value):
    text = " ".join(str(value if value is not None else "").split())
    if len(text) > MAX_DESC_LEN:
        raise ValidationError(f"Description must have at most {MAX_DESC_LEN} characters.")
    return text


def validate_choice(value, options, label):
    text = str(value if value is not None else "").strip()
    for option in options:
        if text.lower() == option.lower():
            return option
    raise ValidationError(f"{label} must be one of: {', '.join(options)}.")


def validate_date(value, label, required=True):
    text = str(value if value is not None else "").strip()
    if not text:
        if required:
            raise ValidationError(f"{label} is required (format YYYY-MM-DD).")
        return ""
    try:
        parsed = datetime.strptime(text, DATE_FMT).date()
    except ValueError:
        raise ValidationError(f"{label} '{text}' is not a valid date (use YYYY-MM-DD).")
    if not (MIN_YEAR <= parsed.year <= MAX_YEAR):
        raise ValidationError(f"{label} year must be between {MIN_YEAR} and {MAX_YEAR}.")
    return parsed.strftime(DATE_FMT)


def validate_minutes(value, label, minimum, maximum):
    text = str(value if value is not None else "").strip()
    try:
        number = int(text)
    except ValueError:
        raise ValidationError(f"{label} must be a whole number of minutes.")
    if number < minimum or number > maximum:
        raise ValidationError(f"{label} must be between {minimum} and {maximum} minutes.")
    return number


def _to_date(text):
    return datetime.strptime(text, DATE_FMT).date()


def validate_task(task, today=None):
    """Cross-field rules. `today` enables the 'no future dates' checks."""
    created = _to_date(task.created_date)
    due = _to_date(task.due_date)
    if due < created:
        raise ValidationError("Due date cannot be earlier than the created date.")
    if today is not None and created > today:
        raise ValidationError("Created date cannot be in the future.")
    if task.status == "Completed":
        if not task.completed_date:
            raise ValidationError("A completed task needs a completed date.")
        done = _to_date(task.completed_date)
        if done < created:
            raise ValidationError("Completed date cannot be earlier than the created date.")
        if today is not None and done > today:
            raise ValidationError("Completed date cannot be in the future.")
    elif task.completed_date:
        raise ValidationError("Only completed tasks can have a completed date.")
    return task


def build_task(task_id, raw, today=None, strict=True):
    """Validate raw (string) inputs and return a Task.

    strict=True  : new/edited data from the user - missing completed date is filled in and
                   dates in the future are rejected.
    strict=False : data read back from the file - nothing is filled in or guessed, so a
                   damaged record is reported instead of being silently repaired.
    """
    today = today or date.today()
    status = validate_choice(raw.get("status") or "Pending", STATUSES, "Status")
    completed = validate_date(raw.get("completed_date", ""), "Completed date", required=False)
    if strict and status == "Completed" and not completed:
        completed = today.strftime(DATE_FMT)
    task = Task(
        task_id=int(task_id),
        title=validate_title(raw.get("title")),
        description=validate_description(raw.get("description", "")),
        category=validate_choice(raw.get("category"), CATEGORIES, "Category"),
        priority=validate_choice(raw.get("priority"), PRIORITIES, "Priority"),
        status=status,
        created_date=validate_date(raw.get("created_date") or today.strftime(DATE_FMT),
                                   "Created date"),
        due_date=validate_date(raw.get("due_date"), "Due date"),
        completed_date=completed,
        estimated_minutes=validate_minutes(raw.get("estimated_minutes"), "Estimated time",
                                           MIN_ESTIMATE, MAX_ESTIMATE),
        actual_minutes=validate_minutes(raw.get("actual_minutes") or 0, "Actual time",
                                        MIN_ACTUAL, MAX_ACTUAL),
    )
    return validate_task(task, today if strict else None)


def apply_update(task, changes, today=None):
    """Return a new validated Task = existing task + changes (only the keys given)."""
    today = today or date.today()
    merged = task.to_dict()
    merged.update({k: v for k, v in changes.items() if v is not None})
    if "status" in changes and changes["status"] is not None:
        new_status = validate_choice(changes["status"], STATUSES, "Status")
        merged["status"] = new_status
        if new_status == "Completed" and not merged.get("completed_date"):
            merged["completed_date"] = today.strftime(DATE_FMT)
        elif new_status != "Completed":
            merged["completed_date"] = ""
    return build_task(task.task_id, merged, today)
