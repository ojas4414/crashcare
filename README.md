# CrashCare (working name)

**Unstop Road Safety Hackathon 2027 · Theme 03: Emergency Care that Saves Crash Victims**

Routes seriously injured highway crash victims to the nearest hospital that can actually treat them, not just the nearest one, and keeps one shared timeline for 108/112, NHAI and the receiving hospital.

> Work in progress (build 11–19 Dec 2026). Sections marked _TODO_ are placeholders. Simulated results are labelled SIMULATED; assumptions are labelled ASSUMPTION.

## 1. Theme and problem
Theme 03: Emergency Care that Saves Crash Victims.

_TODO: ≤ 50-word problem statement from `docs/problem.md`._ Full problem, metric, scope and evidence: [`docs/problem.md`](docs/problem.md).

## 2. Solution overview
Alerts from several sources (NHAI VIDES, 112 calls, our camera detection on uncovered stretches) → human confirmation → capable-hospital matching → ambulance routing (OSRM) → shared 108/112, NHAI and hospital timeline.

Novelty: NHAI says take victims to the nearest hospital; PM-RAHAT/112 points to the nearest designated hospital, and "designated" means AB PM-JAY empanelment or NHA designation (a payment status), not trauma capability. We define "capable", route seriously injured victims to the nearest capable hospital, and measure it.

_TODO: one screenshot of the dispatcher decision screen._

## 3. How it works
_TODO: architecture diagram and data flow (from `docs/architecture.md`)._ CrashCare is a separate lightweight service in `theme3/`; detection is an offline prototype that is not evaluated (recall and false-alarm rate not measured); the demo replays its events as JSON.

## 4. Setup and run
_TODO: commands for a clean clone (no torch/xgboost needed to run the demo)._

## 5. Data and components
_TODO: hospital and ambulance seed data (sourced vs ASSUMPTION fields), OSRM/OpenStreetMap extract (ODbL attribution), detection clips and their licences, component list._

## 6. Results, including where it fails
Metrics (SIMULATED, with vs without the system): M1 crash → dispatch, M2 crash → capable hospital, M3 crash → first hospital (reported next to M2). Night is reported as a slice.

_TODO: results tables, sensitivity charts, detection recall with false alarms per camera-hour, and known failure cases._

## 7. Demo and pitch links
_TODO: demo video (≤ 2 min), pitch deck (≤ 10 slides), PoC ZIP. Every link must open in an incognito window._

## 8. Team
Ojas (solo builder).

---

## Prior work and reuse
CrashCare is built on ClearPath, an earlier project by the same author; its original README is in [`docs/prior-work.md`](docs/prior-work.md). Baseline: git tag `clearpath-baseline`.
- **Reused with disclosure:** ClearPath's dashboard and WebSocket code (patterns, adapted in `theme3/`).
- **New:** everything under `theme3/`, built 11–19 Dec 2026.
- **Detection prototype:** `theme3/detection/` (new code) uses Ultralytics YOLO (AGPL-3.0) as an **optional, separately installed** dependency. Weights are never committed or shipped; the demo needs neither. The prototype's origin, `video-platform` (own work, no licence file yet, commit recorded in `docs/eval-clips.md`), is a reference only; nothing was copied from it.
- _TODO: output of `git diff --stat clearpath-baseline`; other third-party licences._
