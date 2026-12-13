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

## Day 3 — Sun 13 Dec · Idea document first, then the core service

Order matters: the idea document is the safety net, so it comes first. Ground rules from Day 2 (docs/decisions.md "Day 2 review cuts and fixes"): SQLite only, no Stage-2, no breaker or live OSRM client, client-driven demo clock, no replay-run table, no 409 UI.

**3.1 Idea document (8 official points), submit it**
```
Use the road-safety-domain-lead subagent. Read CLAUDE.md, docs/submission-guidelines.md and docs/problem.md (section 9 maps the 8 points). Write docs/idea-doc.md covering the 8 required points: Theme, Problem (the 50-word statement), Road users and place (NH-65 stretch), Solution (the five-step flow; diagram from docs/architecture.md), Novelty (the approved line), Expected impact (mechanism, M1/M2/M3, decomposition; no preliminary numbers; "SIMULATED results by Day 8"), Evidence (sourced rows only; the NH-65 hospital capability gap is stated as "unpublished", no single N-of-M-km percentage), Feasibility (who deploys, cost lines "to be quoted", shadow-mode pilot). Mark every number sourced, ASSUMPTION, DERIVED or SIMULATED. No claims about detection accuracy.
```
Then you read it, export it, and submit it on Unstop before moving on. Then:
```
Use the red-team-judge subagent to review docs/idea-doc.md against docs/submission-guidelines.md; return the text and I'll save it to docs/reviews/day3-idea-doc.md.
```

**3.2 Core service skeleton** (tech-lead delegates to backend; Ojas owns the structure; show the plan first)
```
Use the backend-distributed-systems subagent. Read CLAUDE.md, docs/decisions.md, docs/architecture.md (including Amendments v1.1), docs/architecture-backend.md. Propose the minimal file layout under theme3/ and the plan for: contracts.py (plain dicts, hand validation), db.py (SQLite only, 2 s busy timeout), the t3_ tables that remain after the cuts, incidents.py (state machine with idempotent transitions and the timestamps for M1/M2/M3), hub.py (two channels, seq, heartbeat, bounded queues), app.py on port 8100, replay.py (event_id idempotency, POST /t3/demo/reset), a handoff stub row. Plan first; after I say "go", make the edits. Operator view carries alert level P1/P2/P3/UNKNOWN only: no clinical detail, no `serious`.
```

**3.3 Detection v0 (time-boxed to 3 hours, and to the end of Day 3)**
```
Use the ml-cv-engineer subagent. Read CLAUDE.md, docs/problem.md section 2.3 (camera can only set P2 or UNKNOWN), docs/eval-clips.md and docs/architecture.md. Clone ../video-platform and record its origin, licence and commit in docs/eval-clips.md. Propose the smallest offline detector: pretrained detector + simple tracker + 2 event rules, run on recorded clips, emitting CrashEvent JSON for the replay. Clips: only own or synthetic clips may be shown in the demo and video; list every clip with source and licence in docs/eval-clips.md and run theme3/scripts/check_clips.py. Plan first.
```
**Decision at the end of Day 3 (Ojas, 2026-12-13):** detection is replayed JSON only, an offline prototype that is not evaluated (plumbing tested on synthetic clips, detector found 0 vehicles, recall and false-alarm rate not measured). The S3 claim is removed everywhere. No more detection time; optional on Day 8 at most: one own real-traffic clip (vehicle detection only).

Commit: "Day 3: idea document, core service skeleton".

---

## Day 4 — Mon 14 Dec · ETA matrix, rules, end-to-end skeleton, README draft

```
Use the geospatial-routing-engineer subagent. Read CLAUDE.md, docs/architecture.md (Amendments v1.1) and data/hospital_tier_overlay.csv. Build the precomputed ETA matrix (crash points P000..P149, ambulance bases, overlay hospitals plus any hospital with a sourced ED, and hospital-to-hospital ETAs for the transfer leg) with OSRM once, offline, shipped as theme3/data/eta_matrix.json. eta.py reads the matrix first and otherwise falls back to a straight-line estimate flagged ESTIMATE; no live OSRM client, no circuit breaker. Add the matrix_off fault flag behind CRASHCARE_DEMO=1. Document the ETA assumptions.
```
```
Use the dispatch-optimisation-or subagent. Read CLAUDE.md, docs/problem.md 2.3-2.4 and docs/architecture.md. Write rules.py with the shared pure function returning M2 and M3 for "nearest then transfer" vs "direct" for one incident and scene point, and assign() (memoise or split the destination choice so sweeps are fast), with the human-readable reason. Plan first.
```
```
Use the tech-lead-architect subagent: get the end-to-end path working with fakes where needed (replayed CrashEvent JSON -> incident -> operator confirm -> assign -> timeline over WebSocket), and report what is real vs faked. Commit: "Day 4: end-to-end skeleton".
```
```
Use the road-safety-domain-lead subagent to draft README sections 1, 2 and 5 plus the "Prior work and reuse" table (what is copied and adapted from ClearPath, with commit hash, vs rewritten, vs new), the tier banner and the limitations list (no real authentication, no escalation, no 108 integration, assumed tiers, free-flow ETAs, detection status). Sections 3, 4, 6, 7 stay placeholders.
```

---

## Day 5 — Tue 15 Dec · Simulator and report, mid-build review

```
Use the dispatch-optimisation-or subagent. Read CLAUDE.md, docs/problem.md 2.4 and docs/architecture.md. Build the simulator in theme3/simulator/ on rules.py and assign() (the four arms, sweeps, common random numbers; the alert level for phone-reported crashes is a parameter). The report shows the gain as a function of p and of three overlay scenarios (shipped, all nearest-ED capable, pessimistic); it prints the overlay file hash, the break-even D and p, and states who chose the tiers. M3 is reported next to M2; night is a slice. Never print a single headline gain. Stamp every table "SIMULATED, assumed tiers (9 hospitals)". Save to docs/impact/.
```
```
Use the trauma-ems-clinician subagent to review assign() reasons and the simulator report wording for medical correctness. Then use the red-team-judge subagent for a mid-build review of the repo vs docs/problem.md; I'll save its text to docs/reviews/day5-midbuild.md.
```

---

## Day 6 — Wed 16 Dec · Dashboard and hospital screen

```
Use the control-room-ux subagent. Read CLAUDE.md, docs/architecture.md (Amendments v1.1) and the ClearPath dashboard for patterns only. Wireframe (markdown/ASCII) the dispatcher decision screen: incident queue, an SVG polyline map with no tiles and no external libraries, the nearest vs recommended hospital with the ETA difference and reason, the "nearest then transfer" vs "direct" comparison with M3 shown next to M2, the unconfirmed-alert colours (amber 60 s, red 120 s), the banner and 3 health chips (ETA SOURCE, TIERS: ASSUMED, LIVE/STALE); and the hospital Stage-1 screen (ETA, level, mechanism, possible-transfer flag). The demo has two cases, one where the rule bypasses the nearest hospital and one where it says "go to nearest, flag transfer". Show me before building.
```
```
Go. Build in theme3/static/, fed by CrashCare's WebSocket channels, with durations from the demo clock labelled "simulated". Commit: "Day 6: dashboard".
```

---

## Day 7 — Thu 17 Dec · Failure demo, checks, clean-ZIP run, README, FREEZE

Freeze at the end of today; Day 8 morning is for fixes only.
```
Use the sre-reliability subagent. Read docs/failure-modes.md and docs/architecture.md (Amendments v1.1). Implement only what the cuts kept: the matrix_off fault flag and the ESTIMATE badge, /t3/health (about 5 fields), the 3 SLO gates (S-1 event to screen, S-2 confirm to proposal, S-6 DB-outage invariant) measured with n reported, and the snapshot purge test. Run theme3/scripts/check_clips.py and theme3/scripts/check_firewall.py. Do the clean-ZIP run (docs/failure-modes.md checklist) on a second machine this morning, not at the end.
```
```
Use the road-safety-domain-lead subagent to finish README sections 3, 4, 6, 7 from docs/impact/ and the architecture diagram; keep the limitations and disclosure sections. Commit: "Day 7: freeze".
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
