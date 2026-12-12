# Red-team review: idea document (Day 3)

Reviewer: red-team-judge (read-only; saved by main session). Target: docs/idea-doc.md (first draft, ~1,900 words). Score: **43/70 showable (about 61/100 equivalent)**; PoC and Demo cannot be shown by an idea document.

| Criterion | Max | Score | Reason |
|---|---|---|---|
| Impact | 25 | 14 | Clear mechanism, but no formula, break-even or result |
| PoC | 20 | n/a | not shown by the idea doc |
| Novelty | 10 | 7 | Sharp line and concessions; omits that the principle is standard abroad and that Tamil Nadu's order (E28) is unverified |
| Technical | 10 | 5 | No latency, failure handling or reuse; privacy is one sentence |
| Problem/evidence | 10 | 7 | Numbers match problem.md; sources not visible; "unpublished" overstated; one 2013 stat |
| Feasibility/pilot | 10 | 7 | Strong sponsor and shadow mode; no go/no-go example or data-access line |
| Demo | 10 | n/a | not shown |
| Scalability/cost | 5 | 3 | No cost drivers |

## Verdict
Honest and disciplined: firewall holds, no invented cost, no lives-saved claim. Four weaknesses: (1) no standalone source list (E-numbers point to an internal file); (2) no ClearPath / video-incident-platform disclosure (Unstop prior-work rules still unread); (3) impact chain has no formula or break-even, and "no simulation results yet" cannot ship; (4) "unpublished" is stated as fact but our file only shows we did not source it.

## Checks
- 8 points present, in order. Length about 3.2 pages; target 2-3.
- All statistics match problem.md (42 vs 36; 63,112 deaths in 1,50,177 crashes; road-user counts and shares recomputed correctly, 60.2% combined; 68.5% rural; Giribabu; Dharap; E32; 74%; E7; E8). "Per crash" should be "per reported crash". E32: Telangana Today (8 Jul 2024) gives different NH-65 totals; keep "one news article".
- Unsourced or unlabelled: clinical list of preventable deaths (label as clinician view); "golden hour is debated" (cite E19, E20); pilot "100 to 150 km" and "three months" (label ASSUMPTION); present-tense "fear of police hassle" from a 2013 survey.
- No invented numbers; no rupee figure. Hospital-gap wording has no N-of-M-km figure and would not trip check_firewall.py, but "unpublished" should read "we could not find", and "3 confirmed 24x7 EDs" should read "3 sourced" (two partly from secondary extracts).
- Overlay: only "9 hospitals", labelled ASSUMED; it belongs in Expected impact, not Evidence.
- Nakrekal "added from news" is supported (data/hospitals_nh65.csv H424: source news, all fields unverified; Deccan Chronicle and Medical Dialogues, 5 Sep 2026; Hans India 6 Sep 2026 says staff and equipment still needed). Not sourced in the doc.
- Overclaims: "most to gain from reaching the right hospital" (unsupported, cut); "privacy is by design" (DPDP Act not checked); 60-minute value used "only as a reporting threshold" in section 6 but as a routing cap in section 4 (contradiction); "calibrated to the 2024 survey" is generous (survey covers 2017-2022; say "checked against").
- Privacy and ethics thin; ClearPath reuse not disclosed.
- No disagreement with approved decisions.

## Fixes ranked by marks gained
1. **Impact chain with no numbers (+4 to +6).** Replace "The matching gain scales with p and with the delay at a non-capable hospital (an ASSUMPTION with no Indian measurement)." with the decomposition: gain in M2 about p x (D + T_NC - B), where D is the stabilise-and-refer delay at N (ASSUMPTION), T_NC is re-dispatch plus N-to-C transfer drive, B = C - N is the extra drive; cost in M3 is p x B; helps only when D + T_NC exceeds B; break-even will be published. Detection: gain in M1 about coverage x recall x (R - L - F); helps only when R > L + F; where ATMS or Sanjeevani alerts exist R is already short. Replace "There is no single headline gain, and there are no simulation results yet." with "There is no single headline gain; the simulation reports the gain as a function of p." Day 8: swap in SIMULATED results by p before submitting.
2. **Prior-work disclosure (+2 to +3, avoids disqualification risk).** Add to end of section 4: reuse of ClearPath dashboard and WebSocket scaffolding and video-incident-platform detection approach; what is new and kept in `theme3/`; baseline tagged `clearpath-baseline`. Ojas must read the Unstop prior-work, IP and AI-use rules.
3. **Standalone source list (+2 to +3).** Remove E-numbers and A-numbers from the body; add about 14 entries (author, year, publication, URL) from problem.md section 4; mark news sources "news report, not verified against an official source".
4. **Hospital-gap wording and Nakrekal (+1 to +2).** "We could not find published hospital capability for NH-65 (DERIVED from our hospital file)"; Nakrekal added from news reports, opening and capability not confirmed; "only 3 have a sourced 24x7 emergency department" (two partly from secondary extracts); the Aarogyasri/PM-JAY network list could not be downloaded in our time-box and the Telangana TERI list was not checked; "any figure would mostly reflect how little we could find". Move the assumed-tiers bullet to section 6.
5. **Privacy paragraph (+1).** Never recognises or tracks faces or number plates; not for enforcement; no raw video stored; blurred snapshots; retention an ASSUMPTION to be set with the deployer; pre-alert operational fields only; DPDP Act 2023 compliance not yet checked.
6. **60-minute contradiction (+0.5).** State the two uses separately: reporting threshold (Motor Vehicles Act, not a clinical cutoff) and a bypass total-journey cap (ASSUMPTION; only cite an external guideline if it is in problem.md).
7. **Novelty honesty (+1 to +2).** Add that major-trauma-to-trauma-centre is standard abroad (US field triage; NICE), that our contribution is making it computable on Indian data and measuring it, and that we could not read Tamil Nadu's 2022 emergency-care order (E28); do not quote the unverified rule. Add: "We do not know whether NH-65 already has VIDES or Sanjeevani-style alert coverage."
8. **Feasibility (+1 to +2).** Example no-go threshold in shadow mode (ASSUMPTION, to be agreed with the sponsor); shadow mode needs 108 records and ethics or data-sharing approval, not yet requested; label "100 to 150 km" and "three months" ASSUMPTION.
9. **Smaller wording (+1).** 2013 survey sentence with the 2019 follow-up and MV Act s.134A (only if in problem.md); "per reported crash"; clinician-view label; replace "most to gain" with "They are the most exposed users."; "checked against the Giribabu 2024 survey (crashes 2017 to 2022)".

Limits sentence to add: "Nothing here has been tested on a real highway, with real 108 records or with real hospitals. Every minute figure will be a simulation under our assumptions."

## Cuts to reach about 1,500 words (about 550 words)
Delete "A diagram is in the README."; rural 68.5% sentence and car/taxi/van share; "NH-44 was not chosen..." in section 3; the Sanjeevani "no contact" wording in section 5 (keep one line in section 8); the "NHAI already timestamps tickets" bullet; shorten the numbered Solution list to one line per step; delete the "Highway deaths are concentrated" bullet; one line for other-country context; two sentences for the simulation paragraph; second half of "What we do not claim"; collapse the seven cost bullets into two sentences; delete duplicated "We make no lives-saved claim" and "Results will be simulated only".

## Pre-submit watchlist (Day 9)
Replace "no results yet" with SIMULATED results by p; confirm the Day 3 clip decision (else "detection not evaluated"); re-run check_firewall.py; open every link in an incognito window; Ojas reads and records the Unstop prior-work, IP and AI-use rules.
