# Demo video script (2:00 maximum)

Uses only features that exist in the repo at commit time. Voice-over is written for about 2.5 words a second. Everything on screen is a replayed, synthetic demo; say so. Numbers in square brackets are what the screen showed at build time (free-flow estimates, simulated demo clock); read the number actually on screen, do not read these.

## Set-up before recording (not filmed)
1. PowerShell window A, in the repo: `$env:CRASHCARE_DEMO = "1"; python -m theme3.app` (leave running).
2. Browser at `http://127.0.0.1:8100/t3/ui/operator.html`, window about 1600 px wide, zoom 100%, nothing else open. The banner (DEMO ONLY: hospital tiers are ASSUMED ...) is at the top of the page and must stay in frame in every operator shot; do not scroll it away.
3. PowerShell window B, ready but not visible: `Invoke-RestMethod -Method Post http://127.0.0.1:8100/t3/demo/fault -ContentType "application/json" -Body '{"matrix_off": true}'` typed, not run. A second line ready: the same with `false`.
4. A text editor or browser tab with `docs/impact/report.md` open at section 4 ("Matching gain as a function of p"), and one with `README.md` section 6.
5. Click **Reset** once so the queue is empty. Record the screen at 30 fps with audio from a separate voice track.

## Timeline

| Time | Shot | Voice-over | On-screen exact actions |
|---|---|---|---|
| 0:00-0:20 | **Problem** (20 s) | "On national highways, a seriously injured person can lose time twice. The crash may go unreported for minutes. Then the ambulance takes them to the nearest hospital, which may not be able to treat their injuries. They are stabilised, and sent on. PM-RAHAT points to the nearest designated hospital, but designated is a payment status, not trauma capability." | Title card: "CrashCare, Theme 03", then README section 1 (first paragraph) for 8 s, then the operator screen with the banner. No numbers needed. |
| 0:20-0:32 | Alert arrives | "CrashCare is decision support for the control room. Here is a camera alert on NH-65. It is replayed, from a synthetic clip. Detection is a prototype and is not evaluated." | Click **Demo case 1**. The incident appears under "Needs a decision" with the **replayed** and **synthetic** badges. Hold 3 s on the badges. |
| 0:32-0:52 | Case 1: the rule bypasses the nearest hospital | "A human confirms every alert. The rule compares the nearest emergency department with the nearest assumed-capable hospital. Here the capable hospital is a few minutes further, so it is recommended, with the reason in plain words. The table shows simulated minutes to a capable hospital next to minutes to the first hospital: much earlier at the capable hospital, a little later at the first." | Click the incident row in the queue if it is not already selected. Click **Confirm incident**. Point at (hold 4 s each): the NEAREST and RECOMMENDED columns with "assumed T3" and "assumed T2" labels; the reason sentence; the table "nearest then transfer vs direct" with M2 [125.8 vs 31.8] and M3 [25.2 vs 31.8], labelled "simulated, demo". Banner stays visible. |
| 0:52-1:02 | Dispatch and pre-alert | "The operator accepts. That is the dispatch time. The hospital that should be ready gets a pre-alert: ETA, alert level, mechanism flags and a transfer flag. Nothing about the patient." | Click **Accept assignment: A02** [ambulance id as shown]. In the top bar choose the recommended hospital in the dropdown and click **Open hospital screen**; show the Stage-1 card with "simulated" for 4 s; close or switch back to the operator window. |
| 1:02-1:14 | Case 2: go to nearest, flag transfer | "Not every case is a bypass. At the east end, the capable hospital is beyond the limits. The rule keeps the nearest emergency department, flags a transfer and warns the capable hospital in advance. We do not hide that delay." | Click **Demo case 2**. Click its row. Click **Confirm incident**. Hold 5 s on: recommended = nearest, "transfer flagged", the pre-alert target, the reason sentence, and the M2/M3 table where both columns match. |
| 1:14-1:28 | **Failure cut-in** (12 s) | "If the travel-time file is missing, the system says so and carries on with straight-line estimates." | Switch to window B (small, bottom corner, 3 s) and press Enter on the `true` command. Back to the operator window: the **ETA SOURCE** chip turns amber and reads ESTIMATE and a note appears; click **Demo case 1** and **Confirm incident**: a proposal still appears, route drawn dashed on the map. Hold 5 s. Off camera afterwards: run the `false` command. |
| 1:28-2:00 | **Impact** (30 s, 32 s with end card) | "How much time could this save? We simulated it, and every table is stamped simulated, with assumed hospital tiers chosen by us. There is no single number. If a share p of serious casualties have a nearest emergency department that cannot treat them, and the stabilise-and-refer delay is 90 minutes, an assumed value, the simulated gain is p times about 90 minutes: 18 minutes at p equals 0.2. p is unpublished for this highway. If the nearest hospital is already capable, the system adds delay and no gain. Detection is not evaluated. Minutes are not deaths." | Cut to `docs/impact/report.md` section 4 (or README section 6): scroll slowly so the stamp "SIMULATED, assumed tiers (9 hospitals)" and the p table (p = 0.20: 18.4 and 1.3) are readable for 8 s; then the all-capable scenario table showing negative gain for 4 s. End card, 4 s: the banner sentence and "SIMULATED, assumed tiers (9 hospitals)". |

Word counts: problem 55 words (about 21 s), solution parts 195 words plus pauses (about 70 s with the actions), impact 85 words (about 30 s). If the cut runs over 2:00, drop the pre-alert shot (0:52-1:02) first, then the second sentence of the problem.

## Labels that must be visible at least once
- Banner: every operator shot.
- "replayed" and "synthetic" badges: shot 0:20.
- "simulated, demo" over M2 and M3: shot 0:32.
- "assumed T2 / assumed T3" next to every named hospital: shots 0:32 and 1:02.
- ETA SOURCE: ESTIMATE chip: shot 1:14.
- "SIMULATED, assumed tiers (9 hospitals)" stamp: impact shot.

## Do not say or show
- "Detection accuracy", "recall", "live", "secured", "lives saved", any hospital ranking, any named hospital described as capable (always "assumed-capable").
- The "sparse capable hospitals" or any single table row as a headline.
- A hospital's real name next to a capability claim; ids and "assumed T2" are enough.
- Any number of covered kilometres or hospitals that are not capable (firewall).

## Checks before export
- Every operator shot shows the banner. Length at most 2:00. Audio is clear and music, if any, is licence-free.
- Re-read the numbers on screen against this script; if the scene differs, say what the screen says.
- Run `python theme3/scripts/check_firewall.py`; it scans this file (its name contains "demo-script") for overlay-derived coverage counts and point ids. It cannot hear the voice-over: read the final recording script against the firewall by hand.
