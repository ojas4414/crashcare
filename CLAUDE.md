# CrashCare (working name) — Road Safety Hackathon 2027, Theme 03

Unstop Road Safety Hackathon 2027 · Theme 03: Emergency Care that Saves Crash Victims · submission deadline **20 Dec 2026** (aim to submit 19 Dec).

Deliverables: see docs/submission-guidelines.md. Idea doc due by end of Day 3 (safety net); PoC, video and deck by Day 8.

Product: Alerts from several sources (NHAI VIDES, 112 calls, bystander/SMS, our camera detection on uncovered stretches) → human confirmation → capable-hospital matching → ambulance routing (OSRM) → shared 108/112, NHAI and hospital timeline (WebSocket dashboard). Built on ClearPath (FastAPI, WebSocket, Postgres/SQLite, Docker Compose) and the video-incident-platform detection pipeline.

## Team and hierarchy
Full team map and decision rights: `docs/agents/TEAM.md`. Short version:
- **Ojas** makes the final decisions and owns the code structure.
- **road-safety-domain-lead** decides *what & why* (problem, metric, scope, impact claims). Advisor: **trauma-ems-clinician** (veto on medical claims, severity levels, hospital rules).
- **tech-lead-architect** decides *how & when* (architecture, interfaces, schedule). It may delegate to: ml-cv-engineer, backend-distributed-systems, geospatial-routing-engineer, dispatch-optimisation-or, mobile-low-connectivity, control-room-ux, sre-reliability.
- **red-team-judge** is independent and reports only to Ojas. Its objections are fixed or recorded in `docs/decisions.md` as accepted risks.
- Engineering agents do not change scope; scope questions go to the tech lead, then the domain lead.

## Shared memory (subagents don't see chat history — read these first)
- `docs/problem.md` — problem statement, metric, scope, severity scale (owner: domain lead + clinician)
- `docs/architecture.md` — components, data flow, interfaces (owner: tech lead)
- `docs/failure-modes.md` — failure table, SLOs (owner: SRE)
- `docs/decisions.md` — decision log: date, decision, options, reason, owner
- `docs/status.md` — daily 5-line status (owner: tech lead)
- `docs/reviews/` — red-team reviews, one file per review

## Rules for every agent
- Python: clean and minimal, no type annotations, no unnecessary comments.
- Ojas writes his own structure. Propose designs and **targeted, minimal fixes**; never rewrite whole files. Show the plan or diff before large edits.
- New Theme 03 code goes in `theme3/` (or clearly separate modules) so it's distinguishable from reused ClearPath code. The baseline is git tag `clearpath-baseline`.
- Never invent statistics, quotes or sources. Label simulation results as simulated and assumptions as assumptions.
- Think with the principles in your agent file; never claim to be the people named there.
- Privacy: event metadata and blurred snapshots only; no face or number-plate tracking; short retention.
- Commit small, with clear messages.

## Key facts
- PM-RAHAT (formerly the Cashless Treatment of Road Accident Victims Scheme, 2025), launched 13 Feb 2026: up to ₹1.5 lakh per victim for up to 7 days at designated hospitals; non-designated hospitals stabilise only. Integrated with 112 ERSS and eDAR; 112 callers are told the nearest designated hospital.
- NHAI (Aug 2026): ambulances must reach crashes within 10 km in 10 minutes; its guidelines say take victims to the nearest hospital within 1 hour.
- NHAI VIDES cameras detect incidents and alert ambulances; slated every 10 km.
- Our novelty: NHAI says take victims to the nearest hospital; PM-RAHAT/112 points to the nearest designated hospital, and "designated" means AB PM-JAY empanelment or NHA designation (a payment status), not trauma capability. We define "capable", route seriously injured victims to the nearest capable hospital, and measure it. (Source for 112: PIB press release PRID=2228172, 14 Feb 2026.)
- 108 ambulance service is run by state public-private partnerships; integrate with it, don't replace it.
- Primary metric: minutes from crash to dispatch, and from crash to arrival at a *capable* hospital (simulated, with and without the system).
