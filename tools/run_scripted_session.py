"""Runs the real interactive menu with pre-typed answers and prints a clean transcript
(each answer is echoed after its prompt, as it would appear on screen).
Run from the project root:  python tools/run_scripted_session.py
"""
import builtins
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tracker import cli                                    # noqa: E402

ANSWERS = iter([
    "1", "", "Study DSA basics", "Practice arrays", "Fun", "Study", "", "12-12-2026", "2026-12-12", "abc", "45",
    "3", "python", "", "", "", "n",
    "5", "999", "n",
    "5", "52", "50",
    "6", "52", "n",
    "x",
    "0",
])


def fake_input(prompt=""):
    answer = next(ANSWERS)
    print(f"{prompt}{answer}")
    return answer


work = Path(tempfile.mkdtemp()) / "tasks.csv"
shutil.copy(Path(__file__).resolve().parents[1] / "data" / "tasks.csv", work)
builtins.input = fake_input
cli.run_menu(work, date(2026, 12, 7))
