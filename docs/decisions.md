# Decision log

## 2026-12-11: Problem focus for CrashCare
- **Decision:** Focus on seriously injured crash survivors on non-urban national-highway stretches at night (18:00–06:00). The failure chain is late or absent reporting, followed by first transport to the nearest, non-capable hospital and then onward referral. The headline metric is M2, crash-to-capable-hospital minutes. M1, crash-to-dispatch minutes, is the leading sub-interval. Both are SIMULATED as with vs without the system, using a 4-arm ablation (baseline, detection-only, matching-only, full). No lives-saved figure will be claimed. Details are in `docs/problem.md`.
- **Options considered:**
  1. **Detection delay only.** Rejected. NHAI ATMS already specifies automated accident detection on NHs, and there is no Indian measurement of night reporting delay, so the claim would rest on a single unverified assumption.
  2. **Wrong-hospital first transport only.** This has the strongest Indian evidence (transfer OR 1.87, Dharap 2017; nearest-hospital-then-referral pattern, Giribabu 2024). But on its own it does not use the camera pipeline we are building on.
  3. **Ambulance dispatch or response delay.** Rejected. NHAI already mandates 10-minute response within 10 km, the 108 operators own this, and a hackathon build cannot move fleet size.
  4. **Urban crashes.** Rejected. National highways have the highest deaths per crash (about 42 per 100 in 2023, derived from MoRTH figures).
  5. **Chosen: options 1 and 2 as one chain, measured by one outcome interval (M2).** The ablation arms show how much each part contributes.
- **Reason:** This is the narrowest problem the planned product (detection, then capable-hospital matching, then routing, then dashboard) can credibly move. It is backed by Indian evidence on referral harm, it fits the NHAI/108/112 processes and PM-RAHAT designated hospitals rather than replacing them, and the ablation keeps each feature honest about its own effect.
- **Owner:** road-safety-domain-lead (medical definitions pending trauma-ems-clinician sign-off; Ojas to confirm on Day 1).
- **Status:** Approved by Ojas, 2026-12-11.

## 2026-12-11: Positioning — capable-hospital matching + shared timeline
- **Decision:** The headline is capable-hospital matching plus one shared incident timeline for 108/112, NHAI and the receiving hospital. Detection is one of several alert sources (NHAI VIDES alerts, 112 calls, bystander/SMS, our own camera detection for stretches without coverage) and stays in the demo. Novelty line: NHAI's ambulance guidelines and PM-RAHAT's 112 flow both direct victims to the *nearest* (designated) hospital; we route seriously injured victims to the nearest *capable* one.
- **Options considered:**
  1. **Detection as the headline.** Rejected: NHAI VIDES/ATMS already detects incidents and alerts ambulances on national highways.
  2. **Detection-agnostic, no camera in the demo.** Rejected: most honest but least visual, and drops the existing pipeline.
  3. **Chosen: matching + shared timeline as headline, detection as one alert source.**
- **Reason:** Puts the claim where the Indian evidence is strongest (referral/transfer harm) and where existing NHAI and PM-RAHAT flows leave a gap, while keeping the camera pipeline for uncovered stretches.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Hospital capability tiers and severity/default-routing rule
- **Decision:**
  - **Hospital tiers** (full definitions in `docs/problem.md` section 2.3):
    - T1 comprehensive: T2 plus 24x7 neurosurgery.
    - T2 definitive trauma: 24x7 emergency department, general surgeon, orthopaedic surgeon, anaesthetist, operating theatre, CT, on-site blood and an ICU with a ventilator.
    - T3 stabilisation.
    - T0 not a destination.
    - "Capable" for M2 and S1 means T2 or higher.
  - **Alert-time severity levels:**
    - P1 likely life-threatening (human report only).
    - P2 high-risk mechanism.
    - P3 likely minor (human report only; a camera can never set it).
    - UNKNOWN, **handled as P2**.
    - The crew's re-triage at the scene (CDC/ACS 2021 red/yellow) sets the final destination.
  - **Routing:**
    - RED/P1: go to the nearest T2+ hospital (T1 if head-injury signs) if it is ≤ 60 min away and ≤ 30 min beyond the nearest T3+.
    - YELLOW/P2/UNKNOWN: the same, with a ≤ 20 min margin.
    - Otherwise: go to the nearest T3+, set `transfer_flag` and pre-alert the capable hospital.
    - Override to the nearest 24x7 emergency department if there is an immediate life threat the crew cannot manage.
  - **Designation:** never cross a tier to reach a designated hospital. Prefer a designated hospital at the same tier if it is within C + 10 min (P1) or C + 15 min (others).
- **Options considered:**
  1. **Nearest hospital for everyone.** This is the status quo under the NHAI rule and PM-RAHAT/112, and it keeps the referral delay.
  2. **Absolute journey cap only** (NICE-style 60 min). Allows long bypasses with basic-life-support crews.
  3. **Extra-minutes cap only.** Ignores very long total journeys.
  4. **Chosen: both caps, plus a life-threat override.**
  - Tier structure options:
    1. A single capable/not flag: loses the head-injury need.
    2. **Chosen: three tiers** mapped to MoHFW Levels I/II/III.
    3. Full ACS levels: no Indian verification data.
- **Reason:**
  - Indian evidence links inter-hospital transfer, not prehospital time alone, with death (Dharap 2017).
  - Going direct reaches definitive care sooner, by at least the stabilise-and-refer delay. The caps limit the cost of delaying first hospital care.
  - Defaulting UNKNOWN to P2 handling avoids both referral delay and a blanket-P1 alarm fatigue.
  - The 60-min cap follows NICE NG39. The 30/20-min caps and the 10/15-min designation margins are ASSUMPTION (clinician-proposed) and are swept in the simulation.
- **Owner:** trauma-ems-clinician.
- **Status:** Proposed; Ojas to confirm. Dispatch-optimisation-or to agree the designation margins before Day 5.
