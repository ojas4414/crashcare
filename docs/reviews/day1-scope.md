# Red-team review, Day 1: scope (CrashCare, Theme 03)

**Date:** 2026-12-11 (Day 1 of 9)
**Reviewer:** red-team-judge (independent; reports to Ojas)
**Reviewed:** `docs/problem.md` (main document), measured against `docs/submission-guidelines.md`. Context files: `CLAUDE.md`, `docs/decisions.md`, `docs/status.md`, `docs/agents/TEAM.md`, `docs/COMMANDS.md`, `README.md`. `docs/architecture.md` and `docs/failure-modes.md` exist but are empty. `theme3/` is empty.
**Spot-checked against sources:** E4 (Dharap 2017), E11 (Deccan Chronicle, NHAI 10-minute rule), E12 (Autocar India, PM-RAHAT), plus all DERIVED arithmetic in E1/E24.

> **Correction (Ojas, 2026-12-11), applies to verdict line 3, section 4 item 1, section 5 and section 8 item 1.** "Nearest designated" is correct. The primary source, PIB press release PRID=2228172 (14 Feb 2026), says victims or bystanders can "dial 112 to obtain details of the nearest designated hospital". "Nearest suitable" is a secondary paraphrase (Autocar India, 16 Feb 2026). "Designated" means AB PM-JAY empanelment (or NHA designation), a payment status, not trauma capability. The novelty line is kept and sharpened; see `docs/decisions.md`, "Novelty wording and source". The rest of the review is unchanged.

---

## 0. Verdict in five lines

1. `problem.md` is unusually honest and well sourced for Day 1. The metric design is the strongest part: M1/M2, a 4-arm ablation, a baseline deliberately generous to the status quo, and no lives-saved figure.
2. The biggest marks at risk are **Feasibility (10)**, **Scalability (5)** and **PoC (20)**. Nothing has been written on who deploys it, what it costs or how a pilot runs. The scope in `docs/COMMANDS.md` has also grown beyond the scope in `problem.md`.
3. The novelty line in `decisions.md` **misstates a source**. PM-RAHAT's 112 flow says "nearest **suitable** hospital", not "nearest (designated)". A judge who knows the scheme will catch this.
4. The simulated impact will mostly return its own assumptions (A1, A11) unless it is anchored to one real, non-simulated fact: on how much of the chosen stretch is the nearest emergency department not T2+? That fact needs real hospital data.
5. The README is still ClearPath, including a Flipkart Gridlock badge and a "Response time ↓34%" claim. This is a disclosure and overclaim problem until it is replaced.

---

## 1. Score out of 100 (official marking)

"Plan-implied" means nothing is built yet, so I scored what the plan implies if it is executed as written.

| Criterion | Max | Score | One-line reason |
|---|---|---|---|
| Impact | 25 | **16** (plan-implied) | Clear feature → interval → outcome chain, ablation and sensitivity sweeps, no lives-saved claim. But the gain from matching is driven by A11 (stabilise-and-refer delay, an assumption) and the gain from detection by A1 (also an assumption), and no real stretch data yet anchors how often "nearest ≠ capable". |
| PoC | 20 | **11** (plan-implied) | 10 in-scope items for one person in 9 days. There is a run-from-ZIP risk: an OSRM build plus the torch-heavy ClearPath image. The README is still ClearPath and has none of the 8 required sections. |
| Novelty | 10 | **5** | "Nearest capable vs nearest" is a real gap against the NHAI rule. But 112/PM-RAHAT already says "nearest suitable", NHAI already has an Incident Management System dashboard and NHAI Care tickets (so the shared timeline is not new), and the novelty is not yet shown with stretch data. |
| Technical soundness | 10 | **5** (plan-implied) | Good design choices: human confirmation before dispatch, one timestamped timeline, privacy defaults. But architecture.md and failure-modes.md are empty, and the integration option (status.md) is undecided. |
| Problem and evidence | 10 | **8** | Specific road type, time and failure chain, with 26 sourced items and labelled assumptions. Points lost because the exact stretch is not chosen, the "60-second" statement is about 330 words, the night focus rests on unmeasured A1, and the central E3 source was read only at abstract level. |
| Feasibility and pilot plan | 10 | **2** | Missing: who deploys it, how it fits 108/112/NHAI/hospitals operationally, cost, and pilot design. Only a one-line limitation exists (section 6). |
| Demo | 10 | **5** (plan-implied) | The dashboard and detection are planned, but there is no script, no defined "hard moment", and the 20/70/30 split is not mapped. |
| Scalability and cost | 5 | **1** | Not addressed. |
| **Total** | **100** | **53** | A realistic ceiling with the fixes below is about 70–75. |

---

## 2. Top 3 fixes, ranked by marks gained

### Fix 1: Write the feasibility, pilot and cost section (idea-doc point 8) before Day 3
- **Estimated gain:** +6 to +8 (Feasibility 2 → 7, Scalability 1 → 3).
- **Effort:** 2–3 hours of writing, no code. It is due in the idea document anyway.
- **Concrete change:** add a `problem.md` section 8 (domain lead owns it; clinician reviews the hospital side) covering:
  - **Who deploys it: options and trade-offs.**
    - (a) State health department with the state 108 operator. They own dispatch and hospital lists, but there is one contract per state.
    - (b) NHAI, through the ATMS command centres, NHAI Care and 1033. They own the national highway (NH) network, the cameras and the highway ambulances, but they do not run hospitals.
    - (c) State 112 ERSS. They are the PM-RAHAT entry point, but they are a police-led system.
    - Recommend one pilot sponsor, with the others as data partners. My suggestion is (a) as sponsor and (b) as camera and ambulance data partner, because hospital capability is a health-system fact.
  - **How it fits.** It is a decision-support panel and webhook into the existing dispatcher screen and NHAI IMS. It never replaces them. The operator or crew override is logged.
  - **Pilot.** One stretch of 100–150 km, starting with 3 months in **shadow mode**: the system recommends, humans act as today, and every recommendation is logged against what actually happened. Pilot metrics:
    - S1 from real 108 records
    - observed transfer rate
    - false alerts per camera per day
    - operator minutes spent on alerts

    Go/no-go criteria are stated in advance. This is also the answer to "is this simulated?".
  - **Cost.** List the cost lines, each with a value labelled ASSUMPTION or sourced: one cloud VM plus OSRM per state; a staff-days estimate for the hospital capability audit and its refresh cycle; reuse of existing cameras at no extra hardware cost; optional cameras outside ATMS coverage. Do not invent unit prices. Where no source exists, write "to be quoted".
  - **Scales vs does not scale.** Software, OSRM and the rules scale per state at low marginal cost. The hospital capability registry (manual verification, staff on duty), the integration with each state's 108 operator, and camera coverage outside ATMS do **not** scale.

### Fix 2: Lock a cut scope and a run-from-ZIP plan today, to protect PoC, Demo and Technical marks
- **Estimated gain:** +5 to +7 (PoC 11 → 15, Demo 5 → 7, Technical +1). This mostly avoids losing marks to an unfinished demo.
- **Effort:** about 1 hour of decisions now. It saves roughly 2 build days.
- **Concrete change:**
  - Reconcile `docs/COMMANDS.md` with `problem.md` section 3. COMMANDS.md Day 7 adds a bystander PWA, an SMS gateway, an offline crew app and an escalation chain. Day 5 adds a coverage check and a six-state ambulance model. Day 3 asks for a tracker plus five event rules with `severity_hint`. All of these exceed the agreed scope. Record the cuts in `decisions.md` (see section 6).
  - **Move the simulator to Day 5.** It currently shares Day 8 with the demo video. Impact is worth 25 marks, and the simulator depends on neither detection nor the dashboard; it only needs the ETA matrix and seed data.
  - **Run-from-ZIP plan.**
    - Precompute and ship an OSRM ETA matrix: candidate crash points every 1 km × hospitals and bases.
    - Make live OSRM optional, with a script to rebuild it.
    - Decide the integration option in `status.md`:
      - Option 1 (import ClearPath) keeps the baseline byte-identical, but it drags torch and xgboost into the judges' install.
      - Option 3 (a separate, lightweight CrashCare service that reuses only `db.py`) gives a cleaner ZIP and faster setup, at the cost of some Docker work.
      - **Recommendation: option 3**, because PoC marks depend on a clean run from the ZIP, and the CrashCare demo uses none of the congestion models.
  - **Write the README skeleton now**, with the 8 required section headings, and fill it in as you build.

### Fix 3: Anchor the impact to real stretch data, and report what could make it wrong
- **Estimated gain:** +4 to +6 (Impact +3–4, Novelty +1, Problem and evidence +1).
- **Effort:** about 1 day, mostly data hunting (Day 4).
- **Concrete change:**
  - Build the hospital table for the chosen stretch from real, cited sources: hospital websites, state lists of district hospitals and medical colleges, public lists of empanelled or designated hospitals. Set every field that is not sourced to ASSUMPTION, and report the sourced share ("X of Y fields sourced").
  - Publish one **DERIVED, non-simulated** fact: "on N of the M km of this stretch, the nearest 24x7 emergency department is not T2+, and the nearest T2+ is K min further (OSRM)." This is the strongest single piece of evidence available, and it carries more weight than any Monte Carlo output.
  - In the report, **state how the gain decomposes**. The matching gain is roughly P(nearest is not capable) × (stabilise delay + transfer leg − bypass extra). The first factor comes from real data; the second is assumption A11. Show the break-even point.
  - **Add a harm counter-metric:** crash-to-*first*-hospital minutes per arm (from `T_hosp1`). Bypass delays the start of *any* hospital care, which is the clinician's own concern in Q3. M2 cannot show this harm by construction.
  - **Add a baseline variant that reflects the August 2026 NHAI 10-minute rule and ATMS detection where they exist.** E3 (25–35 min to scene) predates the rule. Either sweep the baseline response time, or pick a stretch without ATMS and say so.

**Cheap fix 4 (30 minutes, +1 to +2 on Novelty): correct the novelty wording.** Details are in section 5.

---

## 3. `problem.md` against the 8 required idea-doc points

| # | Point | Status | What's missing |
|---|---|---|---|
| 1 | Theme | **Partial** | The Haddon cell is given, but `problem.md` never names "Theme 03: Emergency Care that Saves Crash Victims" verbatim. Add one line. |
| 2 | Problem | **Covered** | It is too long for its purpose: the "60-second version" is about 330 words, more than 2 minutes spoken. Write a 50-word version for the idea document and the 20-second problem slot in the video. |
| 3 | Road users and place affected | **Partial** | Road users are covered (NH deaths: two-wheelers 42.5%, pedestrians 17.7%, car occupants 16.7%, E24). The place is "NH-44 or NH-65, roughly 100–150 km", still undecided (A10). Telangana figures are all-roads, not NH. The stretch must be picked before the idea document, not on Day 4. Add any crash counts available for that stretch or district, or state that none exist. |
| 4 | Solution | **Partial** | The scope list is not a solution description for a reader. A 5-step flow (alert source → confirm → match → route → handoff and timeline) and a diagram are needed. `architecture.md` is empty. |
| 5 | Novelty | **Partial** | It exists, but it rests on the word "nearest". The PM-RAHAT 112 wording undercuts it, and the "shared timeline" overlaps with NHAI IMS. See section 5. |
| 6 | Expected impact | **Partial** | The metric and method are excellent, but there are no numbers yet, which is expected. For a Day-3 idea document, give the mechanism, the decomposition formula, the DERIVED stretch fact from Fix 3 if ready, and "SIMULATED results by Day 8". Do **not** put in preliminary figures that the later simulation may contradict. |
| 7 | Evidence | **Covered** | Strong. Before quoting anything, read E3 in full (see section 4). |
| 8 | Feasibility (who deploys, cost) | **Missing** | Fix 1. |

---

## 4. Overclaims, unsourced numbers and labelling

**Verified in this review:**
- E4 matches the paper: 1,181 patients, 70% transferred, 5.10 h median, mortality 27% vs 17%, transfer OR 1.869 (95% CI 1.233–2.561, p = 0.005), and no association with prehospital time.
- E11 matches the article: the "nearest hospital" wording, 10 min within 10 km, Rs 10,000 penalty, and one hour from ticket acceptance on NHAI Care.
- All DERIVED arithmetic checks out:
  - deaths per 100 crashes: NH 42.0, state highways 37.3, all roads 36.0
  - NH death shares 42.5 / 17.7 / 16.7; two-wheelers plus pedestrians = 60.2%
  - NH fatal share 38.3%
  - fatal + grievous: 66.4% all roads, 42.2% Telangana

| # | Location | Issue | Fix |
|---|---|---|---|
| 1 | `decisions.md`, Positioning: "PM-RAHAT's 112 flow ... direct victims to the *nearest* (designated) hospital" | **Misstates the source.** E12's source (Autocar India, 16 Feb 2026) says 112 operators "provide relevant details on the nearest suitable hospital". `problem.md` E12 states this correctly; the decision log does not. | Reword: "NHAI's ambulance order says *nearest* hospital [E11]. PM-RAHAT's 112 flow says *nearest suitable* hospital [E12] but does not define 'suitable' operationally. We define it (tiered capability computed from sourced fields), apply it with explicit bypass caps, and measure it (S1)." |
| 2 | `README.md`: "Response time ↓34%" badge; "Impact — a data-derived estimate (**not an assumption**)" that rests on "a conservative **65% recovery**" | A ClearPath (congestion) claim sitting in the CrashCare repo. It also contradicts itself: it says "not an assumption" and then relies on an assumption. | Replace the README with the CrashCare one. Move the ClearPath README to `docs/prior-work/clearpath-README.md` and reference it from the disclosure section. |
| 3 | `problem.md` section 1: "take victims to the nearest hospital within one hour" | Missing the clock start, which changes the meaning. | Add "of ticket acceptance on NHAI Care [E11]". |
| 4 | `problem.md` section 1, E3 claims ("whether or not it has trauma facilities", "onward referral common", "about 60 min or more") | This is the central evidence for the matching novelty, and it was read only at abstract level. It is a self-reported survey of 225 respondents; who the respondents were is not stated. | Read the full text before Day 3. In the pitch, say "survey of 225 respondents". |
| 5 | Section 1: "5.1 h ... OR 1.87" | Correct, but it is a single urban tertiary centre in Mumbai (2017). Quoted next to NH figures, it reads like highway evidence. | When quoting it, state "single Mumbai tertiary centre, observational". |
| 6 | Section 2.4 calibration: "baseline crash-to-scene 25–35 min [E3]" | The NHAI 10-minute rule (Aug 2026, E11) postdates E3. A judge will say the baseline is stale. | Add a baseline variant or sweep with response time ≤ 10 min, and say whether the chosen stretch has ATMS. |
| 7 | Section 2.4: detection recall labelled **MEASURED** | It will be measured on public clips, which are usually selected because the crash is clearly visible. Recall measured that way does not represent NH CCTV at night. Recall reported **without a false-alarm rate** is a red flag. | Label it "MEASURED on N public clips (source list), not representative of NH CCTV". Measure false alarms per camera-hour on **several hours of normal traffic, including night and parked trucks on the shoulder**. "Vehicle stopped after collision" will fire on every parked truck. Report both numbers together, always. |
| 8 | Section 1 framing: "at night (18:00–06:00)" as the problem boundary | The night focus rests on A1 (unmeasured) and E5 (an association at one AIIMS centre). E2 shows 00:00–06:00 has the *fewest* crashes. The matching gain is not specific to night. | Options: (a) keep night as the boundary and say plainly that it is a hypothesis; (b) make the problem all hours and report night as a key slice. **Recommend (b)**: it keeps the claim honest and does not shrink the population that the strongest evidence (referral harm) applies to. Ojas approved the night focus, so this needs his call. |
| 9 | E15, Zero Fatality Corridor 58.3% | Not re-opened ("taken from TEAM.md"). It is also a multi-intervention programme, not post-crash care. | Do not use it in the pitch unless re-opened. Even then, use it only as "stretch-level programmes can work". |
| 10 | E25, MoHFW levels | Read at snippet level only. | Keep "map loosely". Never say "T2 = MoHFW Level II". |
| 11 | E26, Trunkey | The link points to an author page, not the article. | Fix the citation, or drop it. It is concept-only and nothing depends on it. |
| 12 | Section 2.4 parameter table | Two swept assumptions from the clinician answers are missing from the table: crew under-triage {0, 0.1, 0.3} (Q2) and the head-injury fraction {0.2, 0.4} (Q11). | Add them, or drop the T1 preference in v0 (the clinician offered this). **Recommend dropping T1 in v0**: it is one fewer assumption and one fewer data field to source. |
| 13 | Section 2.4: `T_confirm` | The plan assumes a staffed operator is watching 24x7. | Note it as part of A3, and cost it in Fix 1 (operator minutes, S3). |
| 14 | `TEAM.md` "India facts ... verified Dec 2026" | It says verified, but E15 inside it was not re-opened. | Remove "verified", or verify. |
| 15 | Clinician tiers and routing rule | Status is "Proposed; Ojas to confirm". The Day 5 dispatch logic depends on it. | Ojas: confirm or amend by Day 2, and record it. |

**Labelling check:** SIMULATED / ASSUMPTION / DERIVED / MEASURED are defined and used consistently in `problem.md`. The "50% averted" claim is correctly quarantined. Note that it also appears in the E12 Autocar source, so it may tempt the pitch writer. No lives-saved figure is claimed anywhere in the CrashCare docs.

---

## 5. Novelty check: "nearest capable vs nearest (designated)"

**Is it defensible?** Partly. Against the **NHAI order** it is defensible: that order says "nearest hospital" and does not mention capability (verified, E11). Against **PM-RAHAT/112** it is weaker, because they already say "nearest *suitable*". The defensible claim is not the idea of sending patients to capable hospitals; that idea is old. It is **operationalising "suitable"**:
- a capability tier computed from sourced fields
- explicit bypass caps with a life-threat override
- nearest and recommended shown side by side with the ETA difference and the reason
- measured by S1

**What a skeptical judge would say, and the answer to each:**

| Judge's objection | Answer (evidence or demo moment) |
|---|---|
| "112 operators already send victims to the nearest suitable hospital." | "Suitable" has no published operational definition or capability registry that we found. Show the T2 field list and the stretch map from Fix 3. **Caveat:** we have not seen the 108 or 112 SOPs. Experienced dispatchers may already choose hospitals from local knowledge, so say "we found no published definition", not "nobody does this". |
| "NHAI ATMS/VIDES already detects crashes, and NHAI IMS plus NHAI Care already timestamp tickets." | Concede it. Do not claim the timeline as novel; present it as the measurement instrument. Present camera detection as only for stretches without ATMS, and make the baseline arm include ATMS where it exists. The Deccan Chronicle article itself mentions an NHAI "Incident Management System dashboard". |
| "The 10-minute rule already fixes response." | We do not target response time. A 10-minute arrival followed by the nearest non-capable hospital still means a referral. Demo moment: the same crash, with the ambulance arriving fast, then two destinations, and the timeline diverging. |
| "Tamil Nadu (TAEI) already runs hub-and-spoke trauma routing." | **Not verified in this review.** The domain lead should check TAEI and any similar state protocols before Day 3. If they exist, position CrashCare as decision support that encodes such a protocol for states and stretches without one, and cite TAEI as evidence that the approach is accepted. |
| "Your hospital data is synthetic, so your result is synthetic." | Report the sourced share of fields, and plan a verification audit in the pilot (Fix 1). |
| "Families or private hospitals override destination choices in India." | Overrides are allowed and logged. The pilot measures the override rate. List this under limitations. |

**The single best demo moment for novelty:** a real crash point on the real stretch. The map shows the nearest emergency department (T3, 9 min) and the recommended T2+ hospital (+14 min), with the rule's reason text. A side panel shows the two timelines: direct arrival vs nearest, stabilise and transfer, with the A11 value labelled as an assumption. Then the stretch-level DERIVED fact: "on X% of this stretch, nearest ≠ capable".

---

## 6. Scope risk: one person, 9 days

**Cut or defer first, in this order:**
1. **Day 7 bystander PWA, SMS webhook and offline crew app** (`COMMANDS.md`). Defer all of it. It is already "stretch" in `problem.md`, and it adds no simulated minutes (the kill-test table says "not simulated in v0").
2. **Detection beyond one rule.** Do not build a tracker plus five event rules plus `severity_hint` (COMMANDS Day 3). The camera can only produce UNKNOWN or P2 anyway (section 2.3). Time-box detection to 1 day by reusing video-platform. If it is not working by end of Day 3, fall back to replaying pre-labelled events, disclosed as such. Detection is no longer the headline.
3. **Ambulance six-state machine and "last free ambulance" coverage check** (COMMANDS Day 5). Use free/busy plus the busy-probability sweep (A6).
4. **T1 neurosurgery preference** in v0 (see section 4, item 12).
5. **Second camera type, eDAR prefill, hospital ready/not-ready toggle, failure-mode demo.** Keep these stretch-only. Show at most one degradation in the demo: OSRM down, falling back to a flagged straight-line ETA.

**Protect:**
- seed data and the ETA matrix
- the matching rule with its reason text
- the simulator, moved to Day 5
- the dashboard decision screen
- the README
- the 2-minute video

**Sequencing risk:** the idea document (end of Day 3) and detection v0 (Day 3) fall on the same day, and the stretch is not picked until Day 4. Pick the stretch on Day 2 so the idea document can name it.

---

## 7. Ethics, privacy and reuse disclosure

### Privacy and ethics
The privacy defaults are good: event metadata only, no raw video, no face or plate recognition, 24 h snapshot retention, and a human confirming every alert. Gaps:

1. **Whole-frame blur vs operator confirmation.** A fully blurred snapshot may be too blurred to confirm a crash, which defeats `T_confirm`. Options:
   - (a) the operator sees a live or short unstored clip in the control room, and only the blurred snapshot is stored
   - (b) selective redaction of faces and plates, which needs face/plate *detection* for redaction, conflicting with the current "no face or plate detection" wording
   - (c) a downscaled snapshot only

   **Recommend (a) plus (c).** Reword the rule to "no face or plate recognition or tracking; any detection is used only to redact". That keeps (b) open later.
2. **Retention vs legal need.** 24 h suits the demo. In a real deployment, confirmed incidents may be needed as medico-legal records and for PM-RAHAT police confirmation (24/48 h, E12). Define it per object:
   - snapshots of unconfirmed or rejected alerts: deleted within 24 h
   - snapshots of confirmed incidents: retained only under an explicit legal hold, with an access log
   - metadata: a stated retention period and purpose
3. **Health data in the Stage-2 pre-alert** (age band, sex, injuries, vitals) is sensitive personal data. Send it only to the receiving hospital, never broadcast it on the general WebSocket channel, and log access.
4. **India's data protection law.** Check the obligations of the Digital Personal Data Protection Act, 2023 and its rules, and cite them in the README. I have not verified the specific obligations in this review.
5. **Function creep.** State a purpose limitation in the README: no enforcement, no e-challans, no identity, and footage is not shared for other purposes. This is the Redmon-style concern judges will look for.
6. **Evaluation clips.** Public crash videos show real victims. Use them for evaluation only, blur them in the demo video, and record each source and licence in `eval/`.
7. **Fairness of accuracy.** Report recall separately for two-wheeler and pedestrian crashes and for night clips. These are the highest-risk users (60% of NH deaths) and the hardest cases to detect.

### ClearPath reuse disclosure
- **README:** it still presents ClearPath as the product (Flipkart Gridlock 2.0 badge, congestion claims). Replace it with the CrashCare README and add a **"Prior work and reuse"** section listing:
  - reused as-is: `main.py`, `db.py`, Docker and Compose files
  - reused as patterns only: `index.html` (WebSocket client, Leaflet setup)
  - new: everything under `theme3/`
  - git tag `clearpath-baseline` and the output of `git diff --stat clearpath-baseline`
  - build dates: 11–19 Dec 2026
- **video-platform:** it is not cloned yet. Before reuse, record its origin, licence and the commit hash used.
- **Third-party licences:** if Ultralytics YOLO weights or code are used, check and disclose their licence. Recent Ultralytics releases are AGPL-3.0; verify the version you use. OpenStreetMap data requires ODbL attribution on the map and in the README.
- **Official rules: not verified.** I could not find the 2027 Unstop rules on prior work, IP or AI-tool use. A web search returned only the 2026 IIT Madras edition pages. Ojas should read the logged-in Unstop page and record in `decisions.md`: whether prior work is allowed, whether disclosure is required, and whether AI-assisted development must be declared. Also check that ClearPath's Flipkart Gridlock 2.0 submission terms do not restrict reuse.
- **`CLAUDE.md` and the red-team brief** both refer to work "after 9 Dec 2026" while the build is 11–19 Dec. Use one date consistently in the disclosure.

---

## 8. Decisions needed from Ojas (fix, or record as an accepted risk in `decisions.md`)

1. Correct the PM-RAHAT novelty wording in `decisions.md` (section 4, item 1). **Required.**
2. Night as the problem boundary, or as a reporting slice (section 4, item 8).
3. Confirm or amend the clinician's tiers and routing rule. Drop T1 in v0?
4. Integration option: 1 or 3. Red team recommends 3 for run-from-ZIP.
5. Approve the cut list (section 6) and move the simulator to Day 5.
6. Pick the stretch on Day 2, not Day 4.
7. Replace the README, and check the prior-work rules on Unstop.

## Sources consulted in this review
- [Dharap et al. 2017, J Postgrad Med (PMC5525481)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5525481)
- [Deccan Chronicle, NHAI 10-minute deadline for highway ambulances](https://www.deccanchronicle.com/amp/nation/current-affairs/nhai-sets-10-minute-deadline-for-highway-ambulances-rs-10000-penalty-for-delay-1978877)
- [Autocar India, Government launches PM-RAHAT scheme](https://www.autocarindia.com/industry/government-launches-pm-rahat-scheme-for-road-accident-victims-439046)
- Search for the official rules; no 2027 rules found: [IIT Madras CoERS Road Safety Hackathon page](https://ed.iitm.ac.in/~vb/coers/Hackathon.html), [CoERS Vazhiteer rulebook (2024–25, a different event)](https://coers.iitm.ac.in/wp-content/uploads/2024/10/CoERS-Vazhiteer-competition-rulebook.pdf)

Files reviewed: `docs/problem.md`, `docs/submission-guidelines.md`, `docs/decisions.md`, `docs/status.md`, `docs/agents/TEAM.md`, `docs/COMMANDS.md`, `README.md`, `CLAUDE.md`. Empty: `docs/architecture.md`, `docs/failure-modes.md`.
