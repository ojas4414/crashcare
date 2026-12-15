# Day 7 final pre-submission review (2026-12-15)

Reviewer: red-team-judge (read-only; text saved by the main session).
Status line: `- 2026-12-15 red-team-judge: Day 7 final pre-submit review of the whole repo against the marking table; 62/100 as it stands, about 72 to 75 if the top fixes land (docs/reviews/day7-final.md)`

## Scope and limits
The reviewer did not run code, tests, the firewall script or git. It read:
- Docs: CLAUDE.md, guidelines, README, idea-doc, problem.md, decisions, status, impact report, slo-results, clean-run, demo-script, eval-clips, eta-assumptions, ui-notes, the Day 5 review. Not failure-modes.md.
- Code: rules.py, eta.py, proposal.py, incidents.py, app.py, hub.py, contracts.py, replay.py, operator.js, hospital.js, common.js, operator.html, check_firewall.py, build_zip.py, both demo case files, the overlay, the ambulances CSV, the hospital CSV header.
- Tests: grep matches and selected lines of test_ui_api.py and test_eta.py only.
- Could not verify commit hashes `c75dbac` and `59449ea`, or the README claim that ClearPath files are unchanged.

## 1. Score: 62/100 as it stands
Projected 72 to 75 if fixes 1 to 6 below land.

| Criterion | Marks | Reason |
|---|---|---|
| Impact | 15/25 | Chain from feature to minutes to outcome is explicit (M1, M2, M3, four arms, p and D sweeps); no lives-saved claim. But the gain is essentially (share moved) x D, and D is an assumption. The idea document still says "no results yet" and "Results will be SIMULATED" (idea-doc lines 56, 60), so the scored document carries none of the simulator output. README line 110 misdescribes the D sensitivity. |
| PoC | 14/20 | Clean-run PASS (single machine). 90 tests pass. README has all 8 sections and a "where it fails" section. Against: detection found 0 vehicles on its synthetic clips; UI clicks not tested in a browser; operator call entry is API-only; ZIP, video and deck links are placeholders; demo script has a step that breaks (4a). |
| Novelty | 6/10 | Idea stated up front with concessions. Idea doc omits Telangana's TERI plan (108 takes patients to the nearest trauma care centre, problem.md E29) and Tamil Nadu's TAEI. "NHAI says nearest" premise rests on a news article. |
| Technical soundness | 7/10 | One shared pure rule for dashboard and simulator; idempotent transitions; measured SLO gates with n stated; fault-injection demo; reuse disclosed. No authentication (disclosed). Pre-alert target not refreshed at depart (4b). |
| Problem and evidence | 8/10 | Specific stretch, sourced figures, almost all labelled DERIVED, ASSUMPTION or news. Arithmetic re-checked (42.0 vs 36.0 deaths per 100 crashes, 42.5% two-wheeler, 17.7% pedestrian). E1 vs E24 contradiction about whether the PDF was read remains in problem.md. |
| Feasibility and pilot plan | 6/10 | Sponsor, shadow pilot, go/no-go, cost drivers present. No agency contacted, every cost "to be quoted", thresholds ASSUMPTION. |
| Demo | 4/10 | Script detailed but nothing recorded. About 130 to 160 s against a 120 s cap (4c). Failure cut-in breaks (4a). UI shows real hospital names next to capability while the script says never to (4d). |
| Scalability and cost | 2/5 | No "what scales and what doesn't" in idea doc or README (only problem.md 8.5). All costs placeholders. |
| **Total** | **62/100** | |

## 2. Top fixes, ranked by marks gained

1. **Make the video fit and work (Demo, +3 to +4 and risk removal; about 2 h).**
   - Cut the voice-over to about 280 words (script is about 400; about 300 fit in 2:00 at 2.5 words/s). Script's own totals (55 + 195 + 85 = 335) already exceed 2:00; the impact shot has about 105 words, not 85. Pre-alert shot (about 42 words in 10 s) and case 2 (about 50 words in 12 s) are worst.
   - Change the failure cut-in (1:14-1:28): replace "Click Demo case 1 and Confirm incident" with "Click Reset, switch fault injection ON, click Demo case 1, click Confirm incident". Reset leaves the fault flag alone (app.py:205-211). Alternatively switch the fault on before confirming case 2.
   - Add "assuming a 90-minute stabilise-and-refer delay" to the 0:32 voice-over. The screen shows "direct is about 94 min earlier", which without D reads as a headline.
2. **Put the simulated results into the idea document (Impact, +3; 20 min).**
   - Delete idea-doc line 56 "no results yet" and line 60 "Results will be SIMULATED:". Replace line 58 "the break-even will be published" with the report's finding: "none: gain exceeds cost for every D >= 0, equal weights, ASSUMPTION" (report section 5).
   - Paste README section 6's p table (0.05 to 0.5) and the three-scenario D table, each stamped "SIMULATED, assumed tiers (9 hospitals), D = 90 min ASSUMPTION A11".
   - Add the all-capable result (negative gain). Keep "no lives-saved figure".
3. **Add scalability and cost lines (Scalability, +2; 15 min).** In idea-doc section 8 and README, from problem.md 8.5: "Scales: the software, OSRM per state, the tier rule. Does not scale by itself: the hospital capability registry (manual), per-state 108 integration, camera coverage outside ATMS, 24x7 operator attention." Plus one cost line: "Phase 0 audit placeholder 0.5 to 1 staff-day per hospital per round (ASSUMPTION A18)" (problem.md 8.4).
4. **Record the Unstop prior-work, IP and AI-use rule and disclose AI assistance (protects the whole score; 10 min plus reading the page).**
   - problem.md line 646 still lists this "Still open"; decisions.md (Day 5) says "not yet recorded".
   - README has no AI-assistance statement, yet the ZIP ships `CLAUDE.md` and `.claude/agents/`, and README section 8 says "Ojas (solo builder)". Add to README section 8: "Developed with AI coding assistants (Claude Code); design decisions and review by the author." Adjust to the Unstop rules.
5. **Fix README line 110 (Impact and credibility, +1).** "The M2 gain grows almost one-for-one with D" contradicts the table beside it (16.3 at D=30 to 104.5 at D=240, about 0.42 min per minute of D; share moved 0.46). Replace with: "The mean M2 gain over all serious casualties grows about 0.4 min per minute of D (46% of serious casualties are moved in the shipped scenario), and D is an assumption."
6. **Add the TERI concession to the idea-doc novelty (Novelty, +1; 5 min).** After idea-doc line 50: "Telangana's TERI plan already sends 108 patients to the nearest trauma care centre [E29, news]; we have not seen its capability criteria. Our difference is a computable capability rule with bypass limits, and measuring M2 and M3." Add E29 to the idea-doc source list.
7. **Build a deck of 10 slides or fewer, starting with novelty (about +2 spread; 1.5 h).** No deck file exists. Check every slide against the firewall by hand (check_firewall.py cannot read .pptx or .pdf).
8. **Fix the shared-timeline overclaim (+0.5 to +1; 10 min).** README lines 5 and 19, idea-doc lines 36 and 38 say the timeline is one record "108/112, NHAI and the receiving hospital could all read". The hospital screen shows Stage-1 pre-alert cards only (hospital.js:10-23); no NHAI or 108 view exists. Reword to "one timeline on the operator screen; designed to be shared". State that operator-entered calls go in through `POST /t3/incidents`; operator.html/operator.js have no entry form.
9. **Finish the links (Demo and PoC).** README section 7 has three "to be added" placeholders. Confirm `https://github.com/ojas4414/crashcare.git` (README line 58) is public and has the hackathon commits (`.git/packed-refs` showed `origin/main` at `991bb50`, the baseline; may be stale).

## 3. Claims in README.md or idea-doc.md not in problem.md, impact/report.md, slo-results.md or clean-run.md

README.md:
- Line 5, "one shared timeline that 108/112, NHAI and the receiving hospital could all read". Unsupported: hospital sees pre-alert cards only; no NHAI or 108 view. Same on line 19.
- Line 19, "designed to accept NHAI VIDES and 112 feeds". Design intent, no adapter. Acceptable as worded.
- Line 55, "Python 3.12 (3.10 or later should work)... the demo makes no network calls". Part sourced (clean-run 3.12.0; UI test checks no external URL). "3.10 or later" untested.
- Line 58, git clone URL. Unsupported: nothing shows the repo is public or current.
- Line 68, "about 2 minutes" for the simulator report. Unsupported: no timing record.
- Line 74, "PM-JAY empanelment is `unknown` except two values from an aggregator". Not in problem.md.
- Line 74, "8 hospitals researched by hand". Sourced (problem.md 2.6).
- Line 77, "159 nodes, 25,122 directed pairs", 2026-12-13 fetch, "OSM snapshot date unknown". Sourced in docs/eta-assumptions.md; 159 x 158 correct.
- Line 78, "shipped event comes from a synthetic clip's ground-truth boxes". True for `data/events/`; incomplete: the two demo cases are hand-written events at P040 and P148 with `source_clip: null`. Say so.
- Line 81, "six `t3_` tables" (decisions.md 2026-12-12); "not browser-tested interactively" matches ui-notes.
- Line 90, "46% of serious casualties", "half ... nearest ED not capable by assumption". Sourced: report section 4; overlay-derived and labelled.
- Line 110, "grows almost one-for-one with D". Contradicted by the table above it (about 0.42).
- Line 122, video, deck, ZIP "link to be added". Stale at submission.
- Line 130, "commit `991bb50`" and the tag. Verified. "touches only README.md and .gitignore among existing files": unverified; run `git diff --stat clearpath-baseline` and paste.
- Line 132, "one shared line". Author's comparison (decisions.md Day 6).
- Lines 136 to 141, commits `c75dbac`, `59449ea`, "Day 6 commit". Unverified; replace "Day 6 commit" with a hash.
- Line 146, "operator ids restricted to `op1` to `op99`". Regex `op\d{1,2}` also allows `op0`, `op00`. Trivial.

idea-doc.md:
- Line 15, "fear of police hassle stopped most bystanders helping [8]". problem.md E9: 74% unwilling, fear a main reason for 80 to 88% of them. Say "was the main reason given by most of the bystanders who would not help".
- Line 36, "a 108/112/1033 call entered by the operator, an NHAI ATMS-style alert". First is API-only, second not built. Design statements only.
- Line 42, "detection approach comes from our video-incident-platform". Repo is named `video-platform` elsewhere; README says "reference only; nothing copied". Reconcile name and verb.
- Lines 56, 58, 60: "no results yet", "break-even will be published", "Results will be SIMULATED". Stale.
- Line 69, "497 hospital rows", "only 3 have a sourced 24x7 ED". Sourced (problem.md 2.6).
- Line 75, "4 to 6 weeks", "three months", "100 to 150 km". Sourced (problem.md 8.3, ASSUMPTION).
- Lines 73, 79: Aarogyasri Trust [16], "an unattended alert only turns an on-screen indicator red". Sourced (E31, operator.js).
- No scalability statement; no TERI or TAEI mention.
- Every other number (225 respondents, 22 referrals, 5.1 h, OR 1.87, 42 vs 36, 42.5%/17.7%, 160 crashes/40 deaths/17 black spots, 30/20/60 min) matches problem.md E1, E3, E4, E24, E32 or 2.3.

## 4. Verified bugs, overclaims, privacy and disclosure problems

**a) The demo breaks on a second "Demo case 1" (high; found by reading).** `app.py:169-176` posts the case through normal `ingest`. `incidents.py:235-251` (`find_merge`) merges a camera event into any open camera incident within 1 km and 120 s. The failure cut-in at 1:14 is about 55 to 90 s after the first click, so the click merges into the already DISPATCHED incident 1 and there is no "Confirm incident" button. `test_ui_api.py:74-77` asserts only `status in (200, 201)`, so the test passes while the demo step fails. Fix the script as in Fix 1.

**b) Pre-alert target not refreshed at depart (low).** `incidents.py:228-231` republishes the proposal at depart, but `app.py:101-102` sends the Stage-1 pre-alert only on accept. After a depart priority change the hospital card can point at the old target. ui-notes says the post-depart recommendation is "for reference only"; problem.md Q9 says "updated at T_depart". Add one sentence to README limitations.

**c) Voice-over exceeds 2:00.** See Fix 1; the script's fallback (drop the pre-alert shot) saves only about 17 s.

**d) Script's no-show rule violated by the UI.** demo-script says "a hospital's real name next to a capability claim; ids and 'assumed T2' are enough". `operator.js:230-232` renders `h.id + " " + h.name` beside "assumed T2" and "Assumed-capable: yes"; `operator.js:223` does the same in dropdowns; `hospital.js:61` puts the name in the hospital screen title. The banner mitigates. Either record with the banner in frame and drop the script rule, or change that cell to id plus tier.

**e) "both columns match" for case 2 is loose.** The table has rows "Nearest, then transfer" and "Direct" (`operator.js:263`), not columns; for case 2 they are identical (`test_ui_api.py:62-64`: H481 nearest, H428 pre-alert, gain 0). Say "both rows match". ETA SOURCE chip amber/ESTIMATE matches `common.js:75-77`.

**f) M1 label.** `operator.js:412` says "M1 alert to dispatch"; problem.md defines M1 as crash to dispatch. For camera events T0 is the frame time; "(demo timing, replayed)" tag present. Cosmetic.

**g) Overclaim candidates.** README lines 5 and idea-doc lines 36, 38 (Fix 8). The p table row "p = 0.5: 46.0" is 0.5 x 91.9 per moved patient; the simulated mean over all serious casualties is 42.3 (3A: 42.34; 6.4 at undertriage 0.1: 41.5). Add "(about 8% above the direct simulation, because of the fixed tie-break moves)" or leave as "approximate". "Sparse capable hospitals" gives the largest gain; README line 110 states the caveat.

**h) Privacy and ethics.** Good: banner on both screens; allow-list `operator_view`; forbidden-key test; enumerated override codes; free-text actor replaced by `op1` to `op99` (`app.py:62-64`); `snapshot_ref: null`; no blurring or purge code and README says so. Gaps, one line each: SQLite keeps incident metadata with no purge and README names no metadata retention period; hospital token is a hash of a public default salt (`hub.py:83-85`), which README calls a typo guard; all `/t3` routes unauthenticated, default bind 127.0.0.1 (`app.py:269`), the safe default, worth mentioning. Call `label` free text remains an accepted risk (decisions.md).

**i) Firewall.** No "N of M km" figure in README or idea-doc by reading. README line 90 "half" is overlay-derived and labelled (permitted). The regex cannot catch words such as "half" or "five of nine", so manual line-by-line checks of the video script, deck and voice-over stay on the Day 9 list. ZIP builder uses `git ls-files -co`, so untracked unignored files also ship; `docs/reviews/`, `CLAUDE.md`, `.claude/agents/` go out. Honest, but check it is intended.

**j) Disclosure gaps.**
- AI assistance not mentioned (Fix 4); Unstop prior-work rule not recorded (Fix 4).
- CLAUDE.md, `docs/status.md:50`, `docs/problem.md:285`, architecture.md and decisions.md (Day 1) still say CrashCare "reuses ClearPath's dashboard and WebSocket code"; decisions.md Day 6 supersedes and README says "no code copied". Add a one-line "superseded 2026-12-13: ideas reused, code rewritten" to the first three.
- `docs/status.md` has no Day 7 entries.
- `eta_matrix.json` and `routes_demo.json` are OSM-derived via the OSRM public demo server; README applies ODbL only to the hospital CSV. Add a one-liner covering these two files and state the fetch was a one-off build.
- `video-platform` has no licence file; README says "reference only", fine.
- Ultralytics (AGPL) optional and separately installed, weights not shipped (build_zip.py:21-22, 46-51). Good.
- problem.md E1 says "could not open the MoRTH PDF" while E24 says "read directly". Edit E1 to match.

## 5. Demo script vs the dashboard

Matches (checked against operator.html, operator.js, app.py): "Demo case 1", "Demo case 2", "Reset", "Confirm incident", "Accept assignment: A02" (ambulance at P037 nearest to P040), "Open hospital screen", hospital dropdown, "DEMO: fault injection (off)" and its label change; replayed and synthetic badges (`operator.js:42-47`); "NEAREST emergency department" and "RECOMMENDED" columns, "assumed T2/T3" tier row, reason sentence verbatim; "Nearest, then transfer" and "Direct" rows labelled "simulated, demo"; ETA SOURCE chip amber "ESTIMATE (straight line)", dashed route and map note; banner on every operator shot; "Transfer flagged" and "Pre-alert target" lines (`operator.js:381-385`); hospital screen "simulated" badge; report p table figures in the script (p = 0.20 gives 18.4 and 1.3).

Does not match or breaks:
- 1:14 failure cut-in "click Demo case 1 and Confirm incident" breaks because of the merge (4a).
- 0:32 voice-over omits D (Fix 1).
- "both columns match" should read "both rows" (4e).
- Real hospital names next to "assumed-capable", against the script's own rule (4d).
- Voice-over too long for 2:00 (4c).
- The pre-alert hospital is chosen from the top-bar dropdown, which is not pre-selected to the pre-alert target; name the hospital shown in the decision panel's "Pre-alert target" line when picking it.
- Number brackets ([125.8 vs 31.8], [25.2 vs 31.8]) never verified by a run; read the screen. Accepting the assignment moves numbers slightly because `dispatch_min` then comes from the real t_dispatch (`rules.py:182-186`).

## Final checklist status
- README with 8 sections: done.
- Limitations: done.
- Architecture diagram: ASCII in README only; add an image to the deck.
- Setup from a clean clone: PASS on one machine; second machine or fresh profile not done.
- Demo video at 2 minutes or less: not recorded.
- Deck: not built.
- Links (ZIP, video, deck, repo public): open.
- Unstop rules and AI disclosure: open.
- Day 7 status entry: missing.
