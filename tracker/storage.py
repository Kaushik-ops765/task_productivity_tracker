"""CSV / JSON file storage with safe (atomic) writes."""
import csv
import json
import os
import tempfile
from pathlib import Path

from .config import FIELDS
from .exceptions import StorageError, ValidationError
from .validators import build_task


def load_tasks(path):
    """Read tasks from CSV. Returns (tasks, warnings). Bad rows are skipped, not fatal."""
    path = Path(path)
    if not path.exists():
        return [], []
    tasks, warnings, seen = [], [], set()
    try:
        with open(path, newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                return [], []                      # empty file
            missing = [f for f in FIELDS if f not in reader.fieldnames]
            if missing:
                raise StorageError(f"Data file is missing columns: {', '.join(missing)}")
            for line_no, row in enumerate(reader, start=2):
                try:
                    task = _row_to_task(row)
                    if task.task_id in seen:
                        raise ValidationError(f"duplicate task_id {task.task_id}")
                    seen.add(task.task_id)
                    tasks.append(task)
                except (ValidationError, ValueError, KeyError) as exc:
                    warnings.append(f"Line {line_no} skipped: {exc}")
    except UnicodeDecodeError:
        raise StorageError("Data file is not valid UTF-8 text.")
    except OSError as exc:
        raise StorageError(f"Cannot read '{path}': {exc.strerror or exc}")
    except csv.Error as exc:
        raise StorageError(f"Data file is not valid CSV: {exc}")
    return tasks, warnings


def _row_to_task(row):
    """Validate a stored row (no 'future date' checks, so old data always loads)."""
    return build_task(row["task_id"], row, strict=False)


def save_tasks(path, tasks):
    """Write all tasks to CSV atomically (temp file, then rename)."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            for task in sorted(tasks, key=lambda t: t.task_id):
                writer.writerow(task.to_dict())
        os.replace(tmp_name, path)
    except OSError as exc:
        raise StorageError(f"Cannot save to '{path}': {exc.strerror or exc}")


def export_json(path, tasks):
    """Backup copy of the records in JSON format."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump([t.to_dict() for t in tasks], handle, indent=2)
    except OSError as exc:
        raise StorageError(f"Cannot export to '{path}': {exc.strerror or exc}")
    return path
