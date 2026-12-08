# Phase 1 - Task Management Design and Planning

## 1. Problem
Students lose track of deadlines and cannot see how they really spend time. The system records
tasks, keeps them in a file between runs, and turns the history into numbers and charts that
show what is finished, what is late and where time estimates go wrong.

## 2. Task flow
```
 Add task -> validate -> save to CSV
      |
 View / Search  <-- load CSV --> Update / Complete / Delete -> validate -> save
      |
 Analysis (Pandas) -> summary tables + insights -> charts (PNG)
```
Task life cycle: **Pending -> In Progress -> Completed** (a completed task can be re-opened).

## 3. Task fields
| Field | Type | Rule |
|---|---|---|
| task_id | int | automatic, max id + 1, never reused for an existing task |
| title | text | 3-60 characters, required |
| description | text | optional, up to 200 characters |
| category | choice | Study, Assignment, Project, Personal, Health, Other |
| priority | choice | High, Medium, Low |
| status | choice | Pending, In Progress, Completed |
| created_date | date | YYYY-MM-DD, not in the future |
| due_date | date | YYYY-MM-DD, not before created_date |
| completed_date | date | set automatically on completion, empty otherwise |
| estimated_minutes | int | 5-1440 |
| actual_minutes | int | 0-1440 (0 = not recorded) |

## 4. Category logic
Six fixed categories keep the analysis meaningful (free text would create "study", "Study ", "studying").
Categories map to the student's life: academic work (Study, Assignment, Project) and everything else
(Personal, Health, Other). Input is case-insensitive and stored in the canonical spelling.

## 5. Priority rules
Priority score = weight x 10 (High 3, Medium 2, Low 1) + urgency bonus:
overdue +15, due within 2 days +10, due within 7 days +5. Completed tasks score 0.
The "View all tasks" screen sorts by this score, so an overdue Low task can outrank a distant High one.

## 6. Storage method
CSV file `data/tasks.csv` (opens in Excel, loads directly into Pandas). Reasons: simple, readable,
fits a tabular record. Writes go to a temporary file first and then replace the original, so a crash
cannot leave a half-written file. A JSON export is available as a backup. Damaged rows are skipped
with a warning instead of stopping the program.

## 7. Expected output
- Console tables of tasks (ID, title, category, priority, status, due date, estimate, actual)
- Summary metrics, per-category and priority tables, weekly trend, written insights
- Five PNG charts: weekly created vs completed, completion by category, status by priority,
  estimated vs actual time, tasks completed per weekday

## 8. Architecture
Modules are separated by job: `validators` (rules) -> `manager` (operations) -> `storage` (files);
`analysis` and `visualize` read the saved CSV; `cli` and `main.py` are the only user-facing layer.
