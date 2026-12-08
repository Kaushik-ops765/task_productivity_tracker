"""Renders the text traces in outputs/ as terminal-style PNG images in screenshots/.
Run from the project root:  python tools/make_screenshots.py
(Real screenshots of your own terminal can be added to the same folder.)
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15)
BOLD = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 15)
LINE_H, PAD, PER_PAGE = 21, 18, 56
BG, FG, DIM, ERR, OK = "#1e2127", "#d7dae0", "#7f8591", "#ef6b73", "#8fd18b"

SOURCES = {
    "01_interactive_menu_session": "interactive_session.txt",
    "02_scripted_demo": "demo_trace.txt",
    "03_automated_tests": "test_trace.txt",
    "04_analysis_report": "analysis_report.txt",
}


def colour(line):
    s = line.strip()
    if s.startswith("!") or "rejected" in s or "Error" in s or "warning" in s or "skipped" in s:
        return ERR
    if s.startswith(">>>") or s.startswith("===") or s == "OK" or s.startswith("Saved") or "... ok" in s:
        return OK
    return FG


def render(name, lines, title):
    width_chars = max(len(l) for l in lines) if lines else 40
    width = max(760, int(width_chars * 9.05) + 2 * PAD)
    height = LINE_H * len(lines) + 2 * PAD + 34
    img = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(img)
    for i, c in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        d.ellipse((PAD + i * 22, 11, PAD + i * 22 + 12, 23), fill=c)
    d.text((PAD + 80, 9), title, font=FONT, fill=DIM)
    y = 40 + PAD // 2
    for line in lines:
        d.text((PAD, y), line, font=BOLD if line.startswith(">>>") else FONT, fill=colour(line))
        y += LINE_H
    img.save(ROOT / "screenshots" / name)


for stem, source in SOURCES.items():
    text = (ROOT / "outputs" / source).read_text(encoding="utf-8").replace("\t", "    ").splitlines()
    pages = [text[i:i + PER_PAGE] for i in range(0, len(text), PER_PAGE)] or [[]]
    for n, page in enumerate(pages, 1):
        suffix = f"_p{n}" if len(pages) > 1 else ""
        render(f"{stem}{suffix}.png", page, f"python main.py  -  {source}")
        print("wrote", f"{stem}{suffix}.png")
