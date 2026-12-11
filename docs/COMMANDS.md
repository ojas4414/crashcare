# Claude Code commands — Theme 03 hackathon (11–20 Dec 2026)

How it works:
- Agent files go in `.claude/agents/` → Claude Code loads them as **subagents**.
- `CLAUDE.md` in the repo root loads into every session **and every subagent**, so the hierarchy and rules apply everywhere.
- Subagents **don't see your chat history**. They only see their own file, `CLAUDE.md`, and your message. So every prompt below tells them which `docs/` files to read. The `docs/` folder is the team's shared memory.
- Hierarchy is enforced by tool access: engineering agents have `disallowedTools: Agent` so they can't spawn other agents; `red-team-judge` is read-only; domain lead and clinician can only read, search and write docs.
- **Delegation caveat:** a subagent may not be able to spawn further subagents (this has been reported as filtered out). So when a prompt below says "the tech lead delegates", either run that day as the tech lead (`claude --agent tech-lead-architect`, see the end of this file), or, if the tech lead reports it can't delegate, call the named engineer subagents yourself one after another in the normal session.

Replace `<...>` placeholders with your real paths/URLs.

---

## 0. One-time setup (terminal)

```bash
# 1. Fresh repo from ClearPath, so judges can see exactly what's new
git clone <CLEARPATH_REPO_URL> crashcare
cd crashcare
git tag clearpath-baseline          # everything after this tag = hackathon work
git remote set-url origin <NEW_EMPTY_GITHUB_REPO_URL>
git push -u origin main --tags

# 2. Install the agent team
unzip ~/Downloads/Theme3-agents.zip -d /tmp/t3
mkdir -p .claude/agents docs/agents docs/reviews theme3
cp /tmp/t3/theme3-agents/[01][0-9]-*.md .claude/agents/
rm .claude/agents/00-README.md
cp /tmp/t3/theme3-agents/00-README.md docs/agents/TEAM.md
cp /tmp/t3/theme3-agents/CLAUDE.md ./CLAUDE.md
touch docs/problem.md docs/architecture.md docs/failure-modes.md docs/decisions.md docs/status.md

# 3. Bring in the detection pipeline (as reference)
git clone https://github.com/ojas4414/video-platform ../video-platform

git add -A && git commit -m "Add Theme 03 agent team, CLAUDE.md, docs skeleton"
claude
```

Check inside Claude Code:
```
List the custom subagents in .claude/agents with their names and which tools each is allowed. Confirm CLAUDE.md is loaded. Don't change anything.
```
You should see 11 agents. If one is missing, its header is broken; ask Claude to check that file's header block.

---

## Day 1 — Fri 11 Dec · Problem, metric, scope (no code)

**1.1 Domain lead drafts the problem**
```
Use the road-safety-domain-lead subagent. It should read CLAUDE.md and docs/agents/TEAM.md, then write docs/problem.md with:
1) one specific problem statement (road type, time, failure mode, who dies and why after the crash),
2) the primary metric and how the demo will measure it (simulation is fine, labelled as such),
3) in-scope and out-of-scope lists for a 9-day build by one person,
4) the evidence behind the problem, each item with a source or marked "assumption".
Our idea: highway CCTV/dashcam crash detection → alert → ambulance + capable hospital matching → routing → dashboard, built on ClearPath. No code.
```

**1.2 Clinician adds the medical side**
```
Use the trauma-ems-clinician subagent. Read CLAUDE.md and docs/problem.md. Add sections to docs/problem.md:
- severity scale the detector can output (P1/P2/P3/unknown) and the visual signals for each,
- hospital capability fields for seed data (incl. Cashless Scheme designated yes/no),
- the hospital-choice rule for each severity,
- the time intervals to log.
Mark anything you're unsure of clinically. Don't remove the domain lead's text.
```

**1.3 Red team attacks the scope**
```
Use the red-team-judge subagent. Read CLAUDE.md, docs/agents/TEAM.md and docs/problem.md. Score the plan with the rubric in your file, list the top 3 weaknesses with the cheapest fix for each, and flag every unsupported claim. Return the review as markdown.
```
Then:
```
Save that review to docs/reviews/day1-scope.md exactly as returned.
```

**1.4 You decide** (type your own decisions)
```
Update docs/problem.md with these decisions of mine: <your changes>. Append each decision to docs/decisions.md with today's date, options considered, reason, and owner "Ojas". Then commit: "Day 1: problem, metric, scope".
```

---

## Day 2 — Sat 12 Dec · Architecture and interfaces (no feature code)

**2.1 Tech lead designs, consulting backend + SRE**
```
Use the tech-lead-architect subagent. Read CLAUDE.md, docs/problem.md, docs/decisions.md and the existing ClearPath code. Produce docs/architecture.md (one page) for option 3 (decided Day 1): CrashCare is a separate lightweight service in theme3/ with no torch/xgboost needed to run the demo, reusing ClearPath's dashboard and WebSocket code with disclosure; detection runs offline on recorded clips and ships JSON. Cover components, data flow from crash to dashboard, what's reused from ClearPath vs new in theme3/, and the interface contracts: CrashEvent, Incident (with state machine and timestamps), Ambulance, Hospital, Assignment, eta_matrix(sources, targets), route(a, b), assign(incident, ambulances, hospitals, eta_matrix).
Delegate the schemas and incident state machine to backend-distributed-systems, and a failure-mode table + SLOs (saved to docs/failure-modes.md) to sre-reliability. Log cross-component decisions in docs/decisions.md. No implementation code.
```

**2.1b NH-65 segment and hospital data (stretch decided Day 1)**
```
Use the road-safety-domain-lead subagent with the geospatial-routing-engineer subagent. Read CLAUDE.md, docs/problem.md (sections 2.3, 2.6) and docs/decisions.md. Pick a 120–150 km segment of NH-65 from the Hyderabad ORR towards Kodad. List every hospital within 20 km of it (OpenStreetMap + PM-JAY empanelled list), tag the capability tier where known from a cited source (otherwise unknown, never guessed), and compute "on N of M km, the nearest ED is not capable", saying how unknown tiers were counted. Save to data/hospitals_nh65.csv and docs/problem.md. If the PM-JAY list can't be obtained, say so.
```

**2.2 Review**
```
Use the red-team-judge subagent to review docs/architecture.md and docs/failure-modes.md against docs/problem.md. Save its review to docs/reviews/day2-architecture.md.
```

**2.3 You approve, then scaffold**
```
I approve the architecture with these changes: <changes>. Use the backend-distributed-systems subagent to propose the minimal file layout under theme3/ and the model/schema code only. Show me the plan first; after I say "go", make the edits. Commit: "Day 2: architecture and schemas".
```

---

## Day 3 — Sun 13 Dec · Crash detection v0

```
Use the ml-cv-engineer subagent. Read CLAUDE.md, docs/problem.md (severity scale) and docs/architecture.md (CrashEvent). Look at ../video-platform's detection pipeline. Propose the smallest working crash detector, run offline on recorded clips: pretrained YOLO-family detector + simple tracker + 2 event rules only (decided Day 1; pick the 2 with the best recall/false-alarm trade-off, e.g. vehicle stopped in lane after a sudden stop, two-wheeler/person down on the carriageway). Output CrashEvent JSON files with severity (P2 or UNKNOWN only, per docs/problem.md 2.3) and confidence; the demo replays these JSON outputs. Time-box to 1 day; if it isn't working by end of day, fall back to replaying pre-labelled events, disclosed as such.
Also set up eval/: folder layout, a results table format (recall, false alarms per camera-hour, detection latency), and a hard_cases/ log. List the public clips I should collect (crash + normal traffic, day/night/rain).
Give me the plan and file layout first. I'll write the structure; then fix specific bugs only.
```

When you hit a bug:
```
Use the ml-cv-engineer subagent. File: <path>. Problem: <what happens vs what should>. Error/log: <paste>. Fix only this with a minimal diff. Don't rewrite the file.
```

---

## Day 4 — Mon 14 Dec · Routing + seed data + end-to-end skeleton

```
Use the geospatial-routing-engineer subagent. Read CLAUDE.md and docs/architecture.md. Add an OSRM service to theme3's own compose file (don't edit ClearPath's docker-compose.yml) using the Geofabrik southern-zone or Telangana extract (car profile, MLD pipeline). Write theme3 wrappers for eta_matrix (OSRM table service) and route, with a straight-line fallback that is flagged as an estimate. Document ETA assumptions in docs/architecture.md.
```
```
Use the trauma-ems-clinician subagent and then the geospatial-routing-engineer subagent: create seed data for the demo stretch chosen on Day 2 (see docs/decisions.md): 8–12 hospitals with the capability fields from docs/problem.md, and 6–10 ambulance bases. Mark clearly in the file which values are real and which are illustrative.
```
```
Use the tech-lead-architect subagent: get the demo path working end to end with fakes where needed — fake CrashEvent → incident → assignment → route → WebSocket message. Delegate pieces to the owning engineers. Report what's real vs faked. Commit: "Day 4: end-to-end skeleton".
```

---

## Day 5 — Tue 15 Dec · Dispatch logic + impact simulation + mid-build review

```
Use the dispatch-optimisation-or subagent. Read CLAUDE.md, docs/problem.md (section 2.3 tiers and routing rule) and docs/architecture.md. Implement assign() in theme3/: pick ambulance + hospital by the confirmed rule (nearest T2+ hospital within the bypass caps, else nearest T3+ with transfer_flag and pre-alert; designated hospital preferred only within the same tier; no T1 preference in v1), and return a human-readable reason. Use a simple ambulance state model (free/busy).
```
```
Use the dispatch-optimisation-or subagent. Build the with-vs-without simulation described in docs/problem.md section 2.4 (paired Monte Carlo; SimPy is fine) for the Day 2 stretch: the 4 arms, OSRM travel times from the ETA matrix, the swept assumptions. Output distributions (not just means) of M1 crash→dispatch, M2 crash→capable hospital and M3 crash→first hospital side by side, with night as a slice, plus sensitivity runs. Save charts and a table to docs/impact/. Label everything as simulated.
```
```
Use the trauma-ems-clinician subagent to review assign() and its reasons for medical correctness. Then use the red-team-judge subagent for a mid-build review of the whole repo vs docs/problem.md; save to docs/reviews/day5-midbuild.md.
```

---

## Day 6 — Wed 16 Dec · Dashboard

```
Use the control-room-ux subagent. Read CLAUDE.md, docs/architecture.md and the existing ClearPath dashboard. Wireframe (as markdown/ASCII) the dispatcher screen (incident queue | map | incident card with recommendation + reason + confirm/override + 5-item checklist) and the hospital incoming-patient screen. Show me before building.
```
```
Go. Build the new panels in theme3/, reusing ClearPath's dashboard and WebSocket code (disclosed in the README), fed by CrashCare's own WebSocket channel. Show data age on every live value; never use colour as the only signal. Commit: "Day 6: control-room dashboard".
```

---

## Day 7 — Thu 17 Dec · Reliability + buffer

The bystander web app, SMS gateway and offline crew app were cut on Day 1 (see Future work). Use the spare time as buffer for Days 4–6.
```
Use the sre-reliability subagent. Read docs/failure-modes.md. Add health checks, a system-health panel, structured logs with incident_id and timestamps, and one degradation: OSRM down → flagged straight-line ETA. Script that failure scenario for the demo. Commit: "Day 7: reliability".
```

---

## Day 8 — Fri 18 Dec · Impact write-up + demo

The simulation is built on Day 5. Re-run it here with the final seed data and detection numbers.
```
Use the road-safety-domain-lead subagent to write the impact section and limitations for the README from docs/impact/. Then use the red-team-judge subagent to review the demo flow, the impact claims and the privacy story; save to docs/reviews/day8-demo.md.
```
Fix what the red team flags, then record the demo video.

---

## Day 9 — Sat 19 Dec · Final checks and submit

```
Use the tech-lead-architect subagent to freeze integration: run the stack from a clean clone using only the README instructions and list every step that fails.
```
```
Use the red-team-judge subagent to run the final pre-submit checklist from its file: README, architecture diagram, demo video length vs official limit, clean-clone setup, limitations section, and a disclosure section listing what came from ClearPath / video-platform (see git diff clearpath-baseline --stat) vs what was built 11–19 Dec. Save to docs/reviews/day9-final.md.
```
Submit on Unstop.

---

## Future work (cut from v1 on Day 1; see docs/decisions.md)
- Bystander SOS web app (auto location, 3 questions, optional photo, Good Samaritan reassurance, "also call 108").
- SMS gateway / webhook with a compact format.
- Offline-first crew app with queued, idempotent sync.
- More detection rules, ambulance six-state model and coverage check, T1 neurosurgery preference, unacknowledged-P1 escalation chain.

---

## Every day

**Morning status (2 min):**
```
Use the tech-lead-architect subagent. Read docs/status.md, docs/decisions.md and `git log --since="1 day ago" --oneline`. Append today's 5-line status to docs/status.md: done, next, blocked, risk, scope cut (if any). Then use the red-team-judge subagent to flag the single biggest risk today. Show me both.
```

**When agents disagree:**
```
Use the tech-lead-architect subagent to write both options for <topic> in docs/decisions.md (options, trade-offs, what each agent recommends). Don't decide — I will.
```

**When the schedule slips:**
```
Use the tech-lead-architect subagent with the road-safety-domain-lead subagent: list what to cut so the demo path still works by Day 8. Breadth before depth. Give me a ranked cut list.
```

## Optional: run a whole build session as the tech lead
```bash
claude --agent tech-lead-architect
```
The tech lead becomes the main session (CLAUDE.md still loads) and delegates to the engineers itself. Use this on heavy build days (4–7). Use the normal `claude` session for Days 1, 8 and 9, when the domain lead and red team should lead.
