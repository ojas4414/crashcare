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
Use the tech-lead-architect subagent. Read CLAUDE.md, docs/problem.md, docs/decisions.md and the existing ClearPath code. Produce docs/architecture.md (one page): components, data flow from crash to dashboard, what's reused from ClearPath vs new in theme3/, and the interface contracts: CrashEvent, Incident (with state machine and timestamps), Ambulance, Hospital, Assignment, eta_matrix(sources, targets), route(a, b), assign(incident, ambulances, hospitals, eta_matrix).
Delegate the schemas and incident state machine to backend-distributed-systems, and a failure-mode table + SLOs (saved to docs/failure-modes.md) to sre-reliability. Log cross-component decisions in docs/decisions.md. No implementation code.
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
Use the ml-cv-engineer subagent. Read CLAUDE.md, docs/problem.md (severity scale) and docs/architecture.md (CrashEvent). Look at ../video-platform's detection pipeline. Propose the smallest working crash detector: pretrained YOLO-family detector + tracker + event rules (sudden stop, trajectory intersection, vehicle stopped in lane, two-wheeler down, person on carriageway). Output CrashEvent JSON with severity_hint and confidence.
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
Use the geospatial-routing-engineer subagent. Read CLAUDE.md and docs/architecture.md. Add an OSRM service to docker-compose.yml using the Geofabrik southern-zone or Telangana extract (car profile, MLD pipeline). Write theme3 wrappers for eta_matrix (OSRM table service) and route, with a straight-line fallback that is flagged as an estimate. Document ETA assumptions in docs/architecture.md.
```
```
Use the trauma-ems-clinician subagent and then the geospatial-routing-engineer subagent: create seed data for a demo corridor (<e.g. NH-65 Hyderabad–Suryapet>): 8–12 hospitals with the capability fields from docs/problem.md, and 6–10 ambulance bases. Mark clearly in the file which values are real and which are illustrative.
```
```
Use the tech-lead-architect subagent: get the demo path working end to end with fakes where needed — fake CrashEvent → incident → assignment → route → WebSocket message. Delegate pieces to the owning engineers. Report what's real vs faked. Commit: "Day 4: end-to-end skeleton".
```

---

## Day 5 — Tue 15 Dec · Dispatch logic + mid-build review

```
Use the dispatch-optimisation-or subagent. Read CLAUDE.md, docs/problem.md (hospital-choice rule) and docs/architecture.md. Implement assign() in theme3/: pick ambulance + hospital by survival-oriented rules (nearest capable designated hospital for P1 within a time cap, else stabilise + flag transfer), include a simple coverage check before sending the last free ambulance in a zone, and return a human-readable reason. Model ambulance states (free, en route, at scene, transporting, at hospital, returning).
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
Go. Build the new panels as separate components on top of the ClearPath dashboard shell, fed by the WebSocket channel. Show data age on every live value; never use colour as the only signal. Commit: "Day 6: control-room dashboard".
```

---

## Day 7 — Thu 17 Dec · Bystander/SMS fallback + reliability

```
Use the mobile-low-connectivity subagent. Build: (1) a one-screen mobile web page for bystander SOS (auto location, 3 big questions, optional photo, Good Samaritan reassurance, "also call 108"), (2) an SMS webhook/simulator endpoint with a compact format, (3) a crew status page with offline queueing and idempotent sync. All become CrashEvents via the existing API.
```
```
Use the sre-reliability subagent. Read docs/failure-modes.md. Add health checks, a system-health panel, the unacknowledged-P1 escalation chain, structured logs with incident_id and timestamps, and OSRM-down / detector-down degradation. Script one failure scenario for the demo. Commit: "Day 7: SOS, SMS, reliability".
```

---

## Day 8 — Fri 18 Dec · Impact simulation + demo

```
Use the dispatch-optimisation-or subagent. Build the with-vs-without discrete-event simulation (SimPy is fine) for the demo corridor: crash arrivals, detection delay with our system vs bystander-only reporting at night, false alarms consuming ambulances, OSRM travel times. Output distributions (not just means) of crash→dispatch, crash→scene, crash→capable hospital, plus sensitivity runs on reporting delay, detector recall and fleet size. Save charts and a table to docs/impact/. Label everything as simulated.
```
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
