"""Creates data/tasks.csv with realistic sample records (seeded, so it is reproducible).
Run from the project root:  python tools/generate_sample_data.py
"""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tracker.storage import save_tasks          # noqa: E402
from tracker.validators import build_task       # noqa: E402

TODAY = date(2026, 12, 7)
random.seed(7)

TITLES = {
    "Study": ["Revise Python loops", "Read HTML/CSS notes", "Practice Linux commands", "Revise physics Unit 1",
              "Solve lists exercises", "Review UI/UX notes", "Learn Git branching", "Practice SQL queries"],
    "Assignment": ["Submit Lab 1 flowcharts", "Write Lab 2 shell scripts", "Finish HTML form lab", "CSS Grid worksheet",
                   "Physics lab write-up", "Python functions assignment", "Lab 5 responsive page", "Binary conversion sheet"],
    "Project": ["Design tracker data fields", "Build portfolio page", "Create GitHub repo", "Write project README",
                "Add navbar to site", "Fix CSS layout bugs", "Deploy GitHub Pages", "Draw app wireframes"],
    "Personal": ["Call family", "Clean the room", "Plan weekly budget", "Update LinkedIn profile",
                 "Organise notes folder", "Buy stationery", "Backup laptop files", "Write LinkedIn post"],
    "Health": ["Morning walk", "Gym session", "Sleep before 11 pm", "Stretching routine",
               "Drink 3L water", "Yoga class", "Cycling", "Meal prep"],
    "Other": ["Pay hostel fee", "Renew library card", "Print certificates", "Attend workshop",
              "Reply to emails", "Book train ticket", "Collect ID card", "Update resume"],
}
WEIGHTS = {"Study": 0.25, "Assignment": 0.25, "Project": 0.18, "Personal": 0.12, "Health": 0.12, "Other": 0.08}
COMPLETE_PROB = {"Study": 0.85, "Assignment": 0.92, "Project": 0.75, "Personal": 0.65, "Health": 0.55, "Other": 0.7}
EST = {"Study": (45, 120), "Assignment": (90, 240), "Project": (120, 300),
       "Personal": (20, 60), "Health": (30, 60), "Other": (15, 45)}
pools = {c: random.sample(v, len(v)) for c, v in TITLES.items()}

rows, task_id = [], 1
week = date(2026, 10, 12)                       # a Monday
while week <= date(2026, 11, 30):
    for _ in range(random.choice([5, 6, 6, 7])):
        category = random.choices(list(WEIGHTS), weights=WEIGHTS.values())[0]
        if not pools[category]:
            pools[category] = random.sample(TITLES[category], len(TITLES[category]))
        title = pools[category].pop()
        created = week + timedelta(days=random.randint(0, 4))
        due = created + timedelta(days=random.randint(2, 9))
        priority = random.choices(["High", "Medium", "Low"], weights=[0.3, 0.45, 0.25])[0]
        lo, hi = EST[category]
        est = random.randrange(lo, hi + 1, 5)
        raw = dict(title=title, description=f"{category} task for the week of {week:%d %b}",
                   category=category, priority=priority, created_date=created.isoformat(),
                   due_date=due.isoformat(), estimated_minutes=est)
        if random.random() < COMPLETE_PROB[category]:
            done = min(due + timedelta(days=random.randint(-2, 3)), TODAY)
            done = max(done, created)
            raw.update(status="Completed", completed_date=done.isoformat(),
                       actual_minutes=max(5, round(est * random.uniform(0.75, 1.6) / 5) * 5))
        else:
            raw["status"] = random.choice(["Pending", "Pending", "In Progress"])
        rows.append(build_task(task_id, raw, TODAY))
        task_id += 1
    week += timedelta(days=7)

# a few current tasks for the week of 1-7 December
current = [
    ("Finish tracker project", "Project", "High", "2026-12-12", 240, "In Progress"),
    ("Revise for end-semester exams", "Study", "High", "2026-12-10", 180, "Pending"),
    ("Submit capstone repository", "Assignment", "High", "2026-12-06", 120, "In Progress"),
    ("Morning walk", "Health", "Low", "2026-12-09", 30, "Pending"),
    ("Pay hostel fee", "Other", "Medium", "2026-12-05", 20, "Pending"),
]
for title, cat, pri, due, est, status in current:
    rows.append(build_task(task_id, dict(title=title, description="Current week task", category=cat,
                priority=pri, created_date="2026-12-01", due_date=due, estimated_minutes=est,
                status=status), TODAY))
    task_id += 1

out = Path(__file__).resolve().parents[1] / "data" / "tasks.csv"
save_tasks(out, rows)
print(f"Wrote {len(rows)} sample records to {out}")
