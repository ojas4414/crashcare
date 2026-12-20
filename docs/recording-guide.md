# Recording guide (follow top to bottom; the video is a screen recording of the dashboard plus your voice)

Open http://127.0.0.1:8100/t3/ui/operator.html. Press Ctrl+F5 once. Keep the black banner in view the whole time.

## Get ready (not filmed)
1. Top bar button must say "DEMO: fault injection (off)". If it says ON, click it once.
2. Click **Reset**.
3. Other browser tabs ready: README.md section 1, and docs/impact/report.md at section 4.
4. Start the screen recorder and the microphone.

## STEP 1 (0:00-0:17) Problem
CLICK: nothing. Show the title card, then the README section 1 tab for 6 seconds, then the dashboard tab.
SAY: "A seriously injured highway victim can lose time twice. The crash may go unreported. Then the ambulance takes them to the nearest hospital, which may not treat their injuries. PM-RAHAT says nearest designated hospital, but designated is a payment status, not trauma capability."

## STEP 2 (0:17-0:27) The alert
CLICK: **Demo case 1**.
SHOW: the incident in the left list with the "replayed" and "synthetic" badges. Wait 3 seconds.
SAY: "CrashCare supports the control room. This camera alert on NH-65 is replayed from a synthetic clip. Detection is a prototype and is not evaluated."

## STEP 3 (0:27-0:50) Case 1: the rule picks a capable hospital
CLICK: the incident row, then **Confirm incident**.
SHOW (4 seconds each): the two columns NEAREST and RECOMMENDED with "assumed T3" and "assumed T2"; the reason sentence; the table with the simulated minutes.
SAY: "A human confirms every alert. The rule compares the nearest emergency department with the nearest assumed-capable hospital, with the reason in words. Simulated, assuming a 90-minute stabilise-and-refer delay, an ASSUMPTION, the capable hospital is reached much earlier and the first hospital a little later."

## STEP 4 (0:50-1:00) Dispatch and pre-alert (drop this step first if over 2:00)
CLICK: **Accept assignment**. In the top bar pick the hospital named in "Pre-alert target" in the dropdown, click **Open hospital screen**. Show the card 4 seconds, then go back to the dashboard tab.
SAY: "The operator accepts: that is dispatch. The hospital that should be ready gets a pre-alert with ETA, level and a transfer flag. No patient details."

## STEP 5 (1:00-1:12) Case 2: go to nearest, flag transfer
CLICK: **Demo case 2**, its row, **Confirm incident**. Hold 5 seconds on "transfer flagged", the pre-alert target and the reason.
SAY: "Not every case is a bypass. Here the capable hospital is beyond the limits, so the rule keeps the nearest, flags a transfer and warns the capable hospital."

## STEP 6 (1:12-1:26) Failure demo
CLICK, in this order: **Reset**, then **DEMO: fault injection (off)** (label becomes ON, chip turns amber), then **Demo case 1**, its row, **Confirm incident**.
SHOW: the amber "ESTIMATE" chip and the dashed route. Hold 5 seconds.
SAY: "If the travel-time file is missing, the system says so and falls back to straight-line estimates. This button is a demo-only switch."
AFTER (stop talking, do not film): click the fault button again so it says (off), then **Reset**.

## STEP 7 (1:26-2:00) Impact
CLICK: switch to the report.md tab at section 4. Scroll slowly so the "SIMULATED, assumed tiers (9 hospitals)" stamp and the table row p = 0.20 (18.4 and 1.3) stay readable for 8 seconds, then show the "all nearest-ED capable" table (negative numbers) for 4 seconds. End on the banner sentence for 4 seconds.
SAY: "Everything here is simulated with assumed tiers, so there is no single number. If a share p of serious casualties have a nearest hospital that cannot treat them, the gain is about p times 90 minutes, 18 minutes at p of 0.2, and p is unpublished. If the nearest hospital is already capable, there is no gain. Detection is not evaluated. Minutes are not deaths."

## Rules
- Read the numbers that are on screen, not the ones in the script.
- Never say "live", "lives saved", "accuracy", or call a hospital "capable" without "assumed".
- Total must be 2:00 or less. Time the voice-over alone first.
