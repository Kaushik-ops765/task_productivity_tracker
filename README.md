# Task & Productivity Tracker

A single Python application to plan tasks, store them in a CSV file, analyse productivity with
Pandas and show the results as charts. Built for the five-phase Python project (100 marks).

## Features
- **Task management:** add, view, search/filter, update, mark complete, delete (menu options 1-6)
- **Storage:** every change is saved to `data/tasks.csv` (safe atomic write); JSON backup export
- **Validation:** titles, categories, priorities, dates and minutes are checked; bad input is re-asked
- **Analysis (Pandas):** completion rate, on-time rate, overdue tasks, category and priority tables,
  weekly trend, weekday pattern, estimate-vs-actual time, streaks, written insights
- **Charts (Matplotlib):** 5 labelled PNG charts saved in `charts/`
- **Tests:** 42 automated tests (valid, invalid, boundary and error-handling cases)

## Requirements
Python 3.9 or newer.

```
pip install -r requirements.txt
```

## How to run
Run everything from the project folder.

| Command | What it does |
|---|---|
| `python main.py` | Interactive menu (the main application) |
| `python main.py demo --today 2026-12-07` | Scripted walkthrough on a temporary copy of the data |
| `python main.py report --today 2026-12-07` | Summary tables and insights in the console |
| `python main.py charts` | Regenerates the charts in `charts/` |
| `python main.py test` | Runs all automated tests |

`--data FILE` uses a different CSV file. `--today YYYY-MM-DD` fixes "today" so that overdue counts
and trends are reproducible (the sample data was made for 2026-12-07).

## Project structure
```
main.py                  entry point (menu, demo, report, charts, test)
tracker/
  config.py              categories, priorities, limits, CSV columns
  models.py              Task record
  validators.py          input and cross-field validation
  storage.py             CSV load/save, JSON export, error handling
  manager.py             add / update / delete / search / sort / display
  analysis.py            Pandas analysis and insights
  visualize.py           Matplotlib charts
  cli.py                 console menu
  exceptions.py          custom exceptions
tests/test_tracker.py    automated tests
data/tasks.csv           51 sample records
charts/                  generated charts
outputs/                 output traces (demo, tests, report, menu session)
screenshots/             terminal-style images of the traces
docs/DESIGN.md           Phase 1 design and planning
tools/                   helpers that built the sample data and screenshots
REPORT.pdf / REPORT.docx short report
```

## Sample record
```
task_id,title,description,category,priority,status,created_date,due_date,completed_date,estimated_minutes,actual_minutes
2,Learn Git branching,Study task for the week of 12 Oct,Study,High,Completed,2026-10-13,2026-10-18,2026-10-18,90,125
```

## Submission checklist
Source code `tracker/`, `main.py` | Execution steps (this file) | Sample records `data/tasks.csv` |
Output traces `outputs/` | Screenshots `screenshots/` | Charts `charts/` | Report `REPORT.pdf`
