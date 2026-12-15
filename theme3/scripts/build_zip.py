import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "dist", "crashcare.zip")
DROP_DIRS = {".git", ".vscode", ".venv", "venv", "__pycache__", "node_modules", "dist"}
DROP_SUFFIX = (".db", ".log", ".pyc")


def tracked_files():
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    for rel in out.decode().split("\0"):
        parts = rel.split("/")
        low = rel.lower()
        if not rel or DROP_DIRS & set(parts) or low.endswith(DROP_SUFFIX) or parts[-1] == ".env":
            continue
        if parts[-1].startswith("yolo") and low.endswith(".pt"):
            continue
        if os.path.isfile(os.path.join(ROOT, rel)):
            yield rel


PLACEHOLDERS = ("VIDEO_LINK", "DECK_LINK")


def main():
    if "--allow-placeholders" not in sys.argv:
        text = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
        left = [x for x in PLACEHOLDERS if x in text]
        if left:
            print("README.md still has placeholders: %s (use --allow-placeholders for a test build)" % ", ".join(left))
            sys.exit(1)
    stage = tempfile.mkdtemp(prefix="crashcare_stage_")
    for rel in tracked_files():
        target = os.path.join(stage, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, rel), target)
    subprocess.run([sys.executable, os.path.join(stage, "theme3", "detection", "make_synthetic.py")], check=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, dirs, files in os.walk(stage):
            dirs[:] = [d for d in dirs if d not in DROP_DIRS]
            for name in files:
                path = os.path.join(folder, name)
                z.write(path, os.path.relpath(path, stage).replace("\\", "/"))
    shutil.rmtree(stage)
    check = tempfile.mkdtemp(prefix="crashcare_check_")
    with zipfile.ZipFile(OUT) as z:
        names = z.namelist()
        z.extractall(check)
    weights = [n for n in names if os.path.basename(n).lower().startswith("yolo") and n.lower().endswith(".pt")]
    clips = [n for n in names if n.lower().endswith(".mp4")]
    print("built %s: %d files, clips %s, yolo weights %s" % (OUT, len(names), clips, weights))
    result = subprocess.run([sys.executable, "-I", os.path.join(check, "theme3", "scripts", "check_clips.py")])
    shutil.rmtree(check)
    sys.exit(1 if weights or result.returncode else 0)


main()
