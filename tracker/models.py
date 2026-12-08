"""The Task record."""
from dataclasses import dataclass, asdict


@dataclass
class Task:
    task_id: int
    title: str
    description: str
    category: str
    priority: str
    status: str
    created_date: str          # YYYY-MM-DD
    due_date: str              # YYYY-MM-DD
    completed_date: str        # YYYY-MM-DD or "" if not completed
    estimated_minutes: int
    actual_minutes: int        # 0 = not recorded

    def to_dict(self):
        return asdict(self)
