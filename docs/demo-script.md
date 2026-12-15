# Demo video script (2:00 maximum)

Uses only features that exist in the repo at commit time. Voice-over is written for about 2.5 words a second. Everything on screen is a replayed, synthetic demo; say so. Numbers in square brackets are what the screen showed at build time (free-flow estimates, simulated demo clock); read the number actually on screen, do not read these.

## Set-up before recording (not filmed)
1. PowerShell window A, in the repo: `$env:CRASHCARE_DEMO = "1"; python -m theme3.app` (leave running).
2. Browser at `http://127.0.0.1:8100/t3/ui/operator.html`, window about 1600 px wide, zoom 100%, nothing else open. The banner (DEMO ONLY: hospital tiers are ASSUMED ...) is at the top of the page and must stay in frame in every operator shot; do not scroll it away.
3. The top bar has a **DEMO: fault injection (off)** button, visible only because the service runs with `CRASHCARE_DEMO=1`. No second window is needed.
4. A text editor or browser tab with `docs/impact/report.md` open at section 4 ("Matching gain as a function of p"), and one with `README.md` section 6.
5. Click **Reset** once so the queue is empty. Record the screen at 30 fps with audio from a separate voice track.

## Timeline

| Time | Shot | Voice-over | On-screen exact actions |
|---|---|---|---|
| 0:00-0:17 | **Problem** | "A seriously injured highway victim can lose time twice. The crash may go unreported. Then the ambulance takes them to the nearest hospital, which may not treat their injuries. PM-RAHAT says nearest designated hospital, but designated is a payment status, not trauma capability." | Title card: "CrashCare, Theme 03", then README section 1 (first paragraph) for 6 s, then the operator screen with the banner. No numbers needed. |
| 0:17-0:27 | Alert arrives | "CrashCare supports the control room. This camera alert on NH-65 is replayed from a synthetic clip. Detection is a prototype and is not evaluated." | Click **Demo case 1**. The incident appears under "Needs a decision" with the **replayed** and **synthetic** badges. Hold 3 s on the badges. |
| 0:27-0:50 | Case 1: the rule bypasses the nearest hospital | "A human confirms every alert. The rule compares the nearest emergency department with the nearest assumed-capable hospital with the reason in words. Simulated, assuming a 90-minute stabilise-and-refer delay (ASSUMPTION), the capable hospital is reached much earlier and the first hospital a little later." | Click the incident row in the queue if it is not already selected. Click **Confirm incident**. Point at (hold 4 s each): the NEAREST and RECOMMENDED columns with "assumed T3" and "assumed T2" labels; the reason sentence; the table "nearest then transfer vs direct" with M2 [125.8 vs 31.8] and M3 [25.2 vs 31.8], labelled "simulated, demo". Banner stays visible. |
| 0:50-1:00 | Dispatch and pre-alert | "The operator accepts: that is dispatch. The hospital that should be ready gets a pre-alert with ETA, level and a transfer flag. No patient details." | Click **Accept assignment: A02** [ambulance id as shown]. In the top bar choose the hospital named in the decision panel's "Pre-alert target" line and click **Open hospital screen**; show the Stage-1 card with "simulated" for 4 s; switch back to the operator window. |
| 1:00-1:12 | Case 2: go to nearest, flag transfer | "Not every case is a bypass. Here the capable hospital is beyond the limits, so the rule keeps the nearest, flags a transfer and warns the capable hospital." | Click **Demo case 2**, click its row, click **Confirm incident**. Hold 5 s on: recommended = nearest, "transfer flagged", the pre-alert target, the reason sentence, and the M2/M3 table where both rows match. |
| 1:12-1:26 | **Failure cut-in** | "If the travel-time file is missing, the system says so and falls back to straight-line estimates. This button is a demo-only switch." | Click **Reset**. Click **DEMO: fault injection (off)**; its label changes to "ON: ETA matrix switched off" (Reset does not clear the fault). Click **Demo case 1**, click its row, click **Confirm incident**: the **ETA SOURCE** chip is amber and reads ESTIMATE, a note appears, a proposal still appears and the route is drawn dashed. Hold 5 s. After the cut-in (off camera) click the button again so the label returns to "(off)", then Reset. |
| 1:26-2:00 | **Impact** | "Everything here is simulated with assumed tiers, so there is no single number. If a share p of serious casualties have a nearest hospital that cannot treat them, the gain is about p times 90 minutes, 18 minutes at p of 0.2, and p is unpublished. If the nearest hospital is already capable, there is no gain. Detection is not evaluated. Minutes are not deaths." | Cut to `docs/impact/report.md` section 4 (or README section 6): scroll slowly so the stamp "SIMULATED, assumed tiers (9 hospitals)" and the p table (p = 0.20: 18.4 and 1.3) are readable for 8 s; then the all-capable scenario table showing negative gain for 4 s. End card, 4 s: the banner sentence and "SIMULATED, assumed tiers (9 hospitals)". |

Word count of the voice-over: 250 words (problem 43, alert 24, case 1 43, dispatch 25, case 2 28, failure 22, impact 65). Timed read-through: the text read by the Windows speech synthesiser (System.Speech, default voice and rate, no added pauses) takes 110 s, about 2.3 words a second, so a human read at 2.5 words a second is about 100 s. That leaves 10 to 20 s of slack in 2:00, which is tight; record the voice-over first, time it, and trim before filming the screen. If the cut runs over 2:00, drop the pre-alert shot (0:50-1:00) first, then the second sentence of the problem.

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
- A hospital described as capable without the word "assumed". The operator table shows real hospital names beside "assumed T2"; keep the banner in frame in every such shot and never say a name is "capable".
- Any number of covered kilometres or hospitals that are not capable (firewall).

## Checks before export
- Every operator shot shows the banner. Length at most 2:00. Audio is clear and music, if any, is licence-free.
- Re-read the numbers on screen against this script; if the scene differs, say what the screen says.
- Run `python theme3/scripts/check_firewall.py`; it scans this file (its name contains "demo-script") for overlay-derived coverage counts and point ids. It cannot hear the voice-over: read the final recording script against the firewall by hand.
