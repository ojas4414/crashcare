import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REGISTER = os.path.join(ROOT, "docs", "eval-clips.md")
VIDEO = (".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v")
IMAGE = (".jpg", ".jpeg", ".png")
SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", "cache"}
OK = {"confirmed", "own", "synthetic"}


def register():
    rows = {}
    for line in open(REGISTER, encoding="utf-8"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 7 or cells[0] in ("ID", "") or set(cells[0]) <= {"-", " "}:
            continue
        rows[cells[1].replace("\\", "/")] = cells[-1].lower()
    return rows


def media_files():
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            path = os.path.relpath(os.path.join(folder, name), ROOT).replace("\\", "/")
            low = name.lower()
            if low.endswith(VIDEO) or (low.endswith(IMAGE) and re.search(r"clip|snapshot|eval", path.lower())):
                yield path


def referenced():
    folder = os.path.join(ROOT, "theme3", "data", "events")
    if not os.path.isdir(folder):
        return
    for name in sorted(os.listdir(folder)):
        if name.endswith(".json"):
            doc = json.load(open(os.path.join(folder, name), encoding="utf-8"))
            for event in doc if isinstance(doc, list) else [doc]:
                for key in ("clip_ref", "source_clip"):
                    if event.get(key):
                        yield "%s:%s" % (name, key), event[key].replace("\\", "/")


def main():
    rows = register()
    bad = []
    count = 0
    for path in media_files():
        count += 1
        status = rows.get(path)
        if status is None:
            bad.append("unregistered media: " + path)
        elif status not in OK:
            bad.append("%s media: %s" % (status, path))
    for where, ref in referenced():
        status = rows.get(ref)
        if status not in OK:
            bad.append("%s points at %s (%s)" % (where, ref, status or "unregistered"))
    for line in bad:
        print("FAIL", line)
    print("checked %d media files against %d register rows" % (count, len(rows)))
    sys.exit(1 if bad else 0)


main()
