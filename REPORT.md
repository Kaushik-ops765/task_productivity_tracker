---
title: "Task & Productivity Tracker - Short Report"
---

# 1. Introduction
This project is a single Python application that manages personal tasks, stores them in a CSV file,
analyses productivity with Pandas and presents the findings as charts. It is built in five phases:
design, implementation, analysis, testing and documentation.

# 2. Design (Phase 1)
Each task has eleven fields (ID, title, description, category, priority, status, created, due and
completed dates, estimated and actual minutes). Categories and priorities are fixed lists so the
analysis stays clean. A priority score (weight x 10 plus an urgency bonus for overdue or near-due
tasks) decides the display order. Records are stored in `data/tasks.csv`. Full details are in `docs/DESIGN.md`.

# 3. Implementation (Phase 2)
The code is split into modules: `validators`, `manager`, `storage`, `analysis`, `visualize` and `cli`.
The menu offers add, view, search/filter, update, complete, delete and export. Every change is saved
immediately with an atomic write. Invalid input is re-asked with a clear message instead of crashing.

![Menu session with invalid inputs being rejected](screenshots/01_interactive_menu_session_p1.png){width=85%}

# 4. Analysis and visualization (Phase 3)
The sample file holds 51 tasks created between 12 Oct and 7 Dec 2026.

| Metric | Value |
|---|---|
| Tasks completed | 40 of 51 (78.4%) |
| Completed on or before due date | 57.5% |
| Overdue open tasks | 7 (2 High priority) |
| Average estimate vs actual | 115.8 min vs 138.4 min (about 20% longer) |
| Total time logged | 92.2 hours |
| Longest completion streak | 4 days |

![Tasks created and completed per week](charts/1_weekly_trend.png){width=85%}

![Completion rate by category](charts/2_category_completion.png){width=75%}

![Estimated versus actual time](charts/4_estimate_vs_actual.png){width=85%}

**Insights**

- Study tasks have the best completion rate (91.7%); Project tasks have the weakest (66.7%) and also
  show the largest time overrun (208 min estimated vs 251 min actual).
- Almost every category takes longer than planned, so estimates should be raised by roughly 20%.
- Wednesday is the most productive day (10 tasks); Sunday the quietest (3).
- Only 57.5% of finished tasks met their due date, so earlier starts or softer deadlines are needed.
- The last 7 days (8 completed) were stronger than the 7 days before (4).

The remaining charts (status by priority and weekday productivity) are in `charts/`.

# 5. Testing and exception handling (Phase 4)
The test suite has 42 automated tests and all pass.

| Type | Examples | Result |
|---|---|---|
| Valid | add task, update, complete, search with filters, CSV round trip with commas and quotes | Accepted and saved |
| Invalid | empty title, unknown category, date `2026-02-30`, text instead of minutes, due date before created date, bad task ID | Rejected with a clear message, data unchanged |
| Boundary | title 2/3/60/61 characters, estimate 4/5/1440/1441 minutes, years 1999/2000/2100/2101, leap day | Edges handled correctly |
| Storage errors | missing file, missing columns, non-UTF-8 file, bad rows, unwritable folder | Handled; bad rows are skipped with a warning |
| Analysis edge cases | empty file, no completed tasks, one task only | No crash |

Custom exceptions (`ValidationError`, `TaskNotFoundError`, `StorageError`, `AnalysisError`) are caught in
the menu, so the program never ends with a traceback on user error.

![Automated test run](screenshots/03_automated_tests.png){width=90%}

# 6. Conclusion
The application meets the brief: it plans, stores, validates and analyses tasks inside one program.
The analysis shows how a student's workload behaves, and the tests show that errors are managed.
Possible next steps are recurring tasks, reminders and a graphical interface.

# 7. How to run
`pip install -r requirements.txt`, then `python main.py` (menu), `python main.py demo`,
`python main.py report` or `python main.py test`. See `README.md`.
