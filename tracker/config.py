"""Central configuration: allowed values, limits and the CSV schema (Phase 1 design)."""

CATEGORIES = ["Study", "Assignment", "Project", "Personal", "Health", "Other"]
PRIORITIES = ["High", "Medium", "Low"]
STATUSES = ["Pending", "In Progress", "Completed"]

DATE_FMT = "%Y-%m-%d"

# Boundary limits used by the validators (and tested in tests/)
MIN_TITLE_LEN, MAX_TITLE_LEN = 3, 60
MAX_DESC_LEN = 200
MIN_ESTIMATE, MAX_ESTIMATE = 5, 1440      # minutes (5 min .. 24 h)
MIN_ACTUAL, MAX_ACTUAL = 0, 1440          # 0 = not recorded
MIN_YEAR, MAX_YEAR = 2000, 2100

# Priority rule: base weight x 10, plus an urgency bonus (see manager.priority_score)
PRIORITY_WEIGHT = {"High": 3, "Medium": 2, "Low": 1}

# CSV column order = the task record structure
FIELDS = [
    "task_id", "title", "description", "category", "priority", "status",
    "created_date", "due_date", "completed_date",
    "estimated_minutes", "actual_minutes",
]

DEFAULT_DATA_FILE = "data/tasks.csv"
CHART_DIR = "charts"
