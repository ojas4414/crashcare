import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PORT = 8102
URL = "http://127.0.0.1:%d" % PORT
BANNER = "DEMO ONLY: hospital tiers are ASSUMED, not verified, and are not a rating of any hospital. Not for real dispatch."
results = []


def step(name, fn):
    start = time.perf_counter()
    try:
        detail = fn()
        ok = True
    except Exception as e:
        detail, ok = "%s: %s" % (type(e).__name__, e), False
    seconds = time.perf_counter() - start
    results.append((name, ok, seconds, detail))
    print("%s  %-34s %6.1f s  %s" % ("PASS" if ok else "FAIL", name, seconds, detail), flush=True)
    return ok


def run(cmd, cwd, env=None, timeout=900):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if p.returncode:
        raise RuntimeError("exit %d: %s" % (p.returncode, (p.stdout + p.stderr)[-600:]))
    return p.stdout


def call(method, path, body=None):
    req = urllib.request.Request(URL + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"}, method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def pick_python():
    if shutil.which("py"):
        try:
            out = subprocess.run(["py", "-3.12", "-c", "import sys;print(sys.executable)"], capture_output=True, text=True)
            if out.returncode == 0:
                return out.stdout.strip()
        except OSError:
            pass
    return sys.executable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--python", default=None)
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "clean-run.md"))
    a = ap.parse_args()
    base = tempfile.mkdtemp(prefix="crashcare_clean_")
    folder = os.path.join(base, "unzipped")
    venv = os.path.join(base, "venv")
    python = a.python or pick_python()
    py = os.path.join(venv, "Scripts" if os.name == "nt" else "bin", "python")
    zip_path = os.path.join(ROOT, "dist", "crashcare.zip")
    state = {}

    def build():
        run([sys.executable, os.path.join(ROOT, "theme3", "scripts", "build_zip.py"), "--allow-placeholders"], ROOT)
        return "%.1f MB" % (os.path.getsize(zip_path) / 1e6)

    def extract():
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(folder)
            return "%d files" % len(z.namelist())

    def make_venv():
        run([python, "-m", "venv", venv], base)
        return run([py, "--version"], base).strip() + " (from %s)" % os.path.basename(os.path.dirname(python) or python)

    def install():
        run([py, "-m", "pip", "install", "-q", "-r", "theme3/requirements.txt"], folder)
        listed = run([py, "-m", "pip", "list", "--format=freeze"], folder).lower()
        banned = [n for n in ("torch", "xgboost") if n + "==" in listed]
        if banned:
            raise RuntimeError("heavy packages installed: %s" % banned)
        return "no torch or xgboost"

    def tests():
        out = run([py, "-m", "pytest", "theme3/tests", "-q", "-p", "no:cacheprovider"], folder)
        return [l for l in out.strip().splitlines() if "passed" in l][-1]

    def checks():
        run([py, "theme3/scripts/check_clips.py"], folder)
        run([py, "theme3/scripts/check_firewall.py"], folder)
        return "check_clips and check_firewall pass"

    def serve():
        env = dict(os.environ, CRASHCARE_DEMO="1", CRASHCARE_T3_DB=os.path.join(base, "run.db"), PORT=str(PORT))
        state["proc"] = subprocess.Popen([py, "-m", "theme3.app"], cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        started = time.perf_counter()
        for _ in range(120):
            try:
                if call("GET", "/t3/health")["status"] == "ok":
                    return "health ok after %.1f s (gate S-11: 30 s)" % (time.perf_counter() - started)
            except OSError:
                time.sleep(0.5)
        raise RuntimeError("service did not become healthy")

    def replay():
        call("POST", "/t3/demo/reset", {})
        out = run([py, "-m", "theme3.replay", "theme3/data/events", "--url", URL, "--speed", "1"], folder)
        incidents = call("GET", "/t3/incidents")["incidents"]
        if len(incidents) != 1 or not incidents[0]["replayed"] or not incidents[0]["synthetic"]:
            raise RuntimeError("expected one replayed, synthetic incident, got %s" % incidents)
        iid = incidents[0]["incident_id"]
        call("POST", "/t3/incidents/%s/confirm" % iid, {})
        proposal = call("GET", "/t3/incidents/%s/proposal" % iid)
        return "replayed 1 event; proposal %s via %s" % (proposal["reason_code"], proposal["eta_source"])

    def screens():
        page = urllib.request.urlopen(URL + "/t3/ui/operator.html", timeout=10).read().decode()
        if BANNER not in page:
            raise RuntimeError("banner missing from operator.html")
        hospital = urllib.request.urlopen(URL + "/t3/ui/hospital.html", timeout=10).read().decode()
        if BANNER not in hospital:
            raise RuntimeError("banner missing from hospital.html")
        return "banner present on both screens"

    def fault():
        first = call("POST", "/t3/demo/fault", {"matrix_off": True})["eta_source"]
        health = call("GET", "/t3/health")["eta_source"]
        call("POST", "/t3/demo/fault", {"matrix_off": False})
        back = call("GET", "/t3/health")["eta_source"]
        if (first, health, back) != ("straightline", "straightline", "precomputed"):
            raise RuntimeError((first, health, back))
        return "matrix_off -> straightline -> precomputed"

    ok = step("build ZIP (and check_clips)", build)
    ok = ok and step("extract to temp folder", extract)
    ok = ok and step("create venv", make_venv)
    ok = ok and step("pip install requirements", install)
    ok = ok and step("run tests in the ZIP", tests)
    ok = ok and step("check scripts in the ZIP", checks)
    if ok and step("start service", serve):
        step("replay a sample event", replay)
        step("operator and hospital pages", screens)
        step("failure demo (matrix_off)", fault)
    if state.get("proc"):
        state["proc"].kill()
    shutil.rmtree(base, ignore_errors=True)
    passed = all(r[1] for r in results)
    lines = ["# Clean-run result", "", "Produced by `python theme3/scripts/clean_run.py` on %s (this machine, not a second one). The ZIP is built, extracted to a temp folder, installed into a new venv, tested and run." % time.strftime("%Y-%m-%d"), "",
             "| step | result | seconds | detail |", "|---|---|---|---|"]
    lines += ["| %s | %s | %.1f | %s |" % (n, "PASS" if k else "FAIL", s, str(d).replace("|", "/").replace("\n", " ")) for n, k, s, d in results]
    lines += ["", "**Overall: %s** (%.0f s total). A run on a second machine or a fresh user profile is still to be done." % ("PASS" if passed else "FAIL", sum(r[2] for r in results))]
    open(a.out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\nOverall:", "PASS" if passed else "FAIL")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
