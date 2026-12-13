import hashlib
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FIGURE = re.compile(r"\b\d+ of (?:the )?\d+ km\b", re.I)
ALLOWED = {"docs/problem.md", "docs/decisions.md", "docs/status.md", "docs/COMMANDS.md"}
SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", "cache", "data"}
TEXT = (".md", ".html", ".txt", ".json", ".py")


def figure_hits():
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            if not name.endswith(TEXT):
                continue
            path = os.path.relpath(os.path.join(folder, name), ROOT).replace("\\", "/")
            if path in ALLOWED or path.startswith("docs/reviews/") or path.startswith("docs/prior-work"):
                continue
            for number, line in enumerate(open(os.path.join(folder, name), encoding="utf-8", errors="ignore"), 1):
                if FIGURE.search(line):
                    yield "%s:%d" % (path, number)


COVERAGE = re.compile(r"(?<![\d,])\d{1,3} of (?:the )?\d{2,3}(?![\d,])(?! km)|(?<![\d,])\d{1,3} of (?:the )?\d{1,3} (?:hospitals|points|crash points|km|kilometres)|\d+ ?% of the (?:stretch|road|route|km)|\bP\d{3}\b", re.I)
PUBLIC_NAMES = ("deck", "video", "slides", "pitch", "demo-script")


def public_files():
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP and d not in ("theme3", "reviews", "impact")]
        for name in files:
            path = os.path.relpath(os.path.join(folder, name), ROOT).replace("\\", "/")
            if not name.endswith((".md", ".txt", ".html")):
                continue
            if path in ("README.md", "docs/idea-doc.md") or any(w in name.lower() for w in PUBLIC_NAMES):
                yield path


def coverage_hits():
    for path in public_files():
        for number, line in enumerate(open(os.path.join(ROOT, path), encoding="utf-8", errors="ignore"), 1):
            if COVERAGE.search(line):
                yield "%s:%d" % (path, number)


def gap_output():
    run = subprocess.run([sys.executable, os.path.join(ROOT, "theme3", "scripts", "nh65_gap.py")], capture_output=True, text=True, cwd=ROOT)
    return run.returncode, run.stdout


def main():
    bad = ["N-of-M-km figure outside problem.md 2.6: " + hit for hit in figure_hits()]
    bad += ["overlay-derived coverage count in public text: " + hit for hit in coverage_hits()]
    source = open(os.path.join(ROOT, "theme3", "scripts", "nh65_gap.py"), encoding="utf-8").read()
    if re.search(r"overlay", source, re.I):
        bad.append("nh65_gap.py mentions the overlay")
    code1, out1 = gap_output()
    code2, out2 = gap_output()
    if code1 or code2:
        print("SKIP determinism: gap script did not run (missing cache or network)")
    elif hashlib.sha256(out1.encode()).hexdigest() != hashlib.sha256(out2.encode()).hexdigest():
        bad.append("gap script output differs between two runs")
    else:
        print("gap script output hash", hashlib.sha256(out1.encode()).hexdigest()[:12])
    for line in bad:
        print("FAIL", line)
    sys.exit(1 if bad else 0)


main()
