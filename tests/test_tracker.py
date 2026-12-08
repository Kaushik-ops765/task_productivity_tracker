"""Phase 4 - automated tests: valid, invalid and boundary inputs + error handling."""
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tracker import analysis, storage                                    # noqa: E402
from tracker.exceptions import (ValidationError, TaskNotFoundError,       # noqa: E402
                                StorageError, AnalysisError)
from tracker.manager import TaskManager, priority_score, is_overdue       # noqa: E402
from tracker import validators as v                                       # noqa: E402

TODAY = date(2026, 12, 7)


def valid(**overrides):
    raw = dict(title="Write report", description="", category="Project", priority="High",
               due_date="2026-12-10", estimated_minutes="60")
    raw.update(overrides)
    return raw


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "tasks.csv"
        self.m = TaskManager(self.path, TODAY)


# ------------------------------------------------------------------ validators
class TestValidators(unittest.TestCase):
    # valid
    def test_valid_title_is_trimmed(self):
        self.assertEqual(v.validate_title("  Read   notes "), "Read notes")

    def test_choice_is_case_insensitive(self):
        self.assertEqual(v.validate_choice("hIgH", ["High", "Low"], "Priority"), "High")

    # invalid
    def test_empty_title_rejected(self):
        with self.assertRaises(ValidationError):
            v.validate_title("   ")

    def test_none_title_rejected(self):
        with self.assertRaises(ValidationError):
            v.validate_title(None)

    def test_unknown_category_rejected(self):
        with self.assertRaises(ValidationError):
            v.validate_choice("Fun", ["Study"], "Category")

    def test_bad_date_format_rejected(self):
        for bad in ("10-12-2026", "2026/12/10", "tomorrow", "2026-13-01", "2026-02-30"):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                v.validate_date(bad, "Due date")

    def test_non_numeric_minutes_rejected(self):
        for bad in ("abc", "12.5", "", "1e3"):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                v.validate_minutes(bad, "Estimate", 5, 1440)

    # boundary
    def test_title_length_boundaries(self):
        self.assertEqual(v.validate_title("abc"), "abc")                 # exactly 3
        self.assertEqual(len(v.validate_title("x" * 60)), 60)            # exactly 60
        with self.assertRaises(ValidationError):
            v.validate_title("ab")                                       # 2
        with self.assertRaises(ValidationError):
            v.validate_title("x" * 61)                                   # 61

    def test_description_length_boundary(self):
        self.assertEqual(len(v.validate_description("d" * 200)), 200)
        with self.assertRaises(ValidationError):
            v.validate_description("d" * 201)

    def test_minutes_boundaries(self):
        self.assertEqual(v.validate_minutes("5", "Estimate", 5, 1440), 5)
        self.assertEqual(v.validate_minutes("1440", "Estimate", 5, 1440), 1440)
        for bad in ("4", "1441", "-10", "0"):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                v.validate_minutes(bad, "Estimate", 5, 1440)

    def test_year_boundaries(self):
        self.assertEqual(v.validate_date("2000-01-01", "D"), "2000-01-01")
        self.assertEqual(v.validate_date("2100-12-31", "D"), "2100-12-31")
        for bad in ("1999-12-31", "2101-01-01"):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                v.validate_date(bad, "D")

    def test_leap_day(self):
        self.assertEqual(v.validate_date("2028-02-29", "D"), "2028-02-29")
        with self.assertRaises(ValidationError):
            v.validate_date("2027-02-29", "D")


# ------------------------------------------------------------------ manager
class TestManager(TempDirCase):
    def test_add_valid_task_saves_to_file(self):
        task = self.m.add_task(**valid())
        self.assertEqual(task.task_id, 1)
        self.assertEqual(task.status, "Pending")
        self.assertEqual(len(TaskManager(self.path, TODAY).tasks), 1)   # persisted

    def test_ids_increase_and_are_not_reused_after_delete_of_older(self):
        self.m.add_task(**valid(title="First"))
        self.m.add_task(**valid(title="Second"))
        self.m.delete_task(1)
        self.assertEqual(self.m.add_task(**valid(title="Third")).task_id, 3)

    def test_due_date_same_day_is_allowed(self):
        self.assertEqual(self.m.add_task(**valid(due_date="2026-12-07")).due_date, "2026-12-07")

    def test_due_date_before_created_rejected(self):
        with self.assertRaises(ValidationError):
            self.m.add_task(**valid(due_date="2026-12-06"))

    def test_invalid_add_leaves_data_unchanged(self):
        with self.assertRaises(ValidationError):
            self.m.add_task(**valid(category="Nope"))
        self.assertEqual(len(self.m.tasks), 0)

    def test_update_changes_fields(self):
        self.m.add_task(**valid())
        task = self.m.update_task(1, priority="Low", title="New name")
        self.assertEqual((task.priority, task.title), ("Low", "New name"))

    def test_update_invalid_value_rejected_and_original_kept(self):
        self.m.add_task(**valid())
        with self.assertRaises(ValidationError):
            self.m.update_task(1, priority="Urgent")
        self.assertEqual(self.m.get(1).priority, "High")

    def test_update_missing_task(self):
        with self.assertRaises(TaskNotFoundError):
            self.m.update_task(99, title="Ghost task")

    def test_complete_sets_date_and_minutes(self):
        self.m.add_task(**valid())
        task = self.m.complete_task(1, "75")
        self.assertEqual((task.status, task.completed_date, task.actual_minutes),
                         ("Completed", "2026-12-07", 75))

    def test_reopen_clears_completed_date(self):
        self.m.add_task(**valid())
        self.m.complete_task(1, 30)
        self.assertEqual(self.m.update_task(1, status="Pending").completed_date, "")

    def test_complete_with_invalid_minutes(self):
        self.m.add_task(**valid())
        with self.assertRaises(ValidationError):
            self.m.complete_task(1, "-5")
        self.assertEqual(self.m.get(1).status, "Pending")

    def test_delete_then_not_found(self):
        self.m.add_task(**valid())
        self.m.delete_task(1)
        with self.assertRaises(TaskNotFoundError):
            self.m.get(1)

    def test_non_numeric_id_rejected(self):
        with self.assertRaises(ValidationError):
            self.m.get("abc")

    def test_search_filters(self):
        self.m.add_task(**valid(title="Python loops", category="Study", priority="Low"))
        self.m.add_task(**valid(title="Lab report", category="Assignment"))
        self.assertEqual(len(self.m.search(keyword="PYTHON")), 1)           # case-insensitive
        self.assertEqual(len(self.m.search(category="assignment")), 1)
        self.assertEqual(len(self.m.search(keyword="lab", priority="Low")), 0)   # AND logic
        self.assertEqual(len(self.m.search()), 2)                           # no filter = all

    def test_search_bad_filter_rejected(self):
        with self.assertRaises(ValidationError):
            self.m.search(status="Done")

    def test_priority_score_and_overdue(self):
        self.m.add_task(**valid(due_date="2026-12-08", priority="High"))    # 30 + 10
        self.m.add_task(**valid(title="Later", due_date="2026-12-30", priority="Low"))   # 10
        a, b = self.m.tasks
        self.assertEqual(priority_score(a, TODAY), 40)
        self.assertEqual(priority_score(b, TODAY), 10)
        self.assertFalse(is_overdue(a, TODAY))
        self.assertTrue(is_overdue(a, date(2026, 12, 9)))
        self.assertEqual(self.m.sorted_by_priority()[0].task_id, a.task_id)


# ------------------------------------------------------------------ storage
class TestStorage(TempDirCase):
    def test_missing_file_gives_empty_list(self):
        self.assertEqual(storage.load_tasks(self.path.parent / "nothing.csv"), ([], []))

    def test_round_trip_keeps_commas_and_quotes(self):
        self.m.add_task(**valid(title='Read "Python", chapter 3', description="a, b, c"))
        loaded = TaskManager(self.path, TODAY).tasks[0]
        self.assertEqual(loaded.title, 'Read "Python", chapter 3')
        self.assertEqual(loaded.description, "a, b, c")

    def test_missing_columns_raise_storage_error(self):
        self.path.write_text("task_id,title\n1,x\n")
        with self.assertRaises(StorageError):
            TaskManager(self.path, TODAY)

    def test_bad_rows_are_skipped_with_warning(self):
        self.m.add_task(**valid())
        with open(self.path, "a", encoding="utf-8") as f:
            f.write("2,Bad,,Study,High,Completed,2026-12-01,2026-12-05,,60,0\n")   # no completed date
            f.write("x,Bad id,,Study,High,Pending,2026-12-01,2026-12-05,,60,0\n")   # id not a number
            f.write("1,Duplicate,,Study,High,Pending,2026-12-01,2026-12-05,,60,0\n")  # duplicate id
        loaded = TaskManager(self.path, TODAY)
        self.assertEqual(len(loaded.tasks), 1)
        self.assertEqual(len(loaded.load_warnings), 3)

    def test_non_utf8_file_raises_storage_error(self):
        self.path.write_bytes(b"\xff\xfe\x00bad")
        with self.assertRaises(StorageError):
            storage.load_tasks(self.path)

    def test_empty_file_gives_no_tasks(self):
        self.path.write_text("")
        self.assertEqual(TaskManager(self.path, TODAY).tasks, [])

    def test_unwritable_location_raises_storage_error(self):
        blocker = Path(self._tmp.name) / "file.txt"
        blocker.write_text("x")
        with self.assertRaises(StorageError):
            storage.save_tasks(blocker / "tasks.csv", [])     # parent is a file, not a folder

    def test_json_export(self):
        self.m.add_task(**valid())
        out = storage.export_json(Path(self._tmp.name) / "b.json", self.m.tasks)
        self.assertIn('"title": "Write report"', out.read_text())


# ------------------------------------------------------------------ analysis
class TestAnalysis(TempDirCase):
    def _fill(self):
        self.m.add_task(**valid(title="Task one", category="Study", created_date="2026-12-01"))
        self.m.add_task(**valid(title="Task two", category="Study", created_date="2026-12-01",
                                due_date="2026-12-05"))
        self.m.add_task(**valid(title="Task three", category="Health", created_date="2026-12-01"))
        self.m.complete_task(1, 90)
        self.m.complete_task(3, 30)

    def test_summary_numbers(self):
        self._fill()
        s = analysis.overall_summary(analysis.load_dataframe(self.path), TODAY)
        self.assertEqual((s["total_tasks"], s["completed"], s["pending"]), (3, 2, 1))
        self.assertEqual(s["completion_rate_pct"], 66.7)
        self.assertEqual(s["overdue"], 1)                    # task two is past due and open

    def test_category_and_weekly_tables(self):
        self._fill()
        df = analysis.load_dataframe(self.path)
        cat = analysis.category_summary(df)
        self.assertEqual(cat.loc["Study", "completion_pct"], 50.0)
        self.assertEqual(int(analysis.weekly_trend(df)["completed"].sum()), 2)

    def test_empty_data_raises_analysis_error(self):
        storage.save_tasks(self.path, [])
        with self.assertRaises(AnalysisError):
            analysis.load_dataframe(self.path)

    def test_missing_file_raises_storage_error(self):
        with self.assertRaises(StorageError):
            analysis.load_dataframe(self.path.parent / "missing.csv")

    def test_single_completed_task_does_not_crash(self):
        self.m.add_task(**valid())
        self.m.complete_task(1, 10)
        df = analysis.load_dataframe(self.path)
        self.assertTrue(analysis.generate_insights(df, TODAY))
        self.assertEqual(analysis.longest_streak(df), 1)

    def test_no_completed_tasks_does_not_crash(self):
        self.m.add_task(**valid())
        df = analysis.load_dataframe(self.path)
        self.assertEqual(analysis.overall_summary(df, TODAY)["completion_rate_pct"], 0.0)
        self.assertTrue(analysis.generate_insights(df, TODAY))


if __name__ == "__main__":
    unittest.main(verbosity=2)
