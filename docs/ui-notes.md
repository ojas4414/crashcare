# UI notes (Day 6 dashboard and hospital screen)

Files: `theme3/static/` (`operator.html`, `hospital.html`, `app.css`, `common.js`, `map.js`, `operator.js`, `hospital.js`), served at `/t3/ui/`. Plain HTML, CSS and JS; no build step, no CDN, no fonts, tiles or images.

## Layout
- Operator screen: banner, status chips (ETA SOURCE, TIERS: ASSUMED, CONNECTION: LIVE or STALE), then three columns: queue (left), decision panel (centre), timeline (right). The SVG map is a full-width band below them, not beside them, because the 150 km road is about four times wider than tall.
- Queue groups: "Needs a decision" (REPORTED, CONFIRMED), "In progress", "Closed or rejected"; inside each group, sorted by crew priority or alert level, then age. Unconfirmed rows turn amber after 60 s and red after 120 s, with a text marker as well as colour.
- Decision panel order: header, next step, proposal age and ETA source, nearest vs recommended table, reason sentence verbatim, nearest-then-transfer vs direct table (M3 and M2, labelled "simulated, demo"), transfer flag and pre-alert target, ambulance, then the buttons for the current state (one primary action), then override.
- Hospital screen: Stage 1 cards only (alert level, crew priority if set, drive time from scene, mechanism flags, possible-transfer flag, "simulated"). A cancelled card is struck through and sinks to the bottom.

## Real versus faked
- Real: everything comes from the service over REST and WebSocket (proposal, `compare_destinations`, routes from cached OSRM geometry, pre-alert routing).
- Faked or simulated: the events (synthetic, replayed), ambulance movement (the demo clock input sends `sim_minutes`), hospital tiers (assumed), designation (assumed or unknown), M2 and M3 (simulated, demo; the 90 min transfer delay and 12 min scene time are ASSUMPTIONS printed under the table).
- Not built: hospital Accept or Divert buttons, the 5-item confirm-time checklist, sound for new P1 alerts (a one-time outline flash is there), a hospital-screen link outside demo mode.
- After the patient has left the scene the proposal is recomputed from the scene for reference; the panel says so.

## Testing
- Python: `theme3/tests/test_ui_api.py` covers the new endpoints, the demo-only routes, the static pages (banner present, no external URL, no `url()` or `@import`) and the pre-alert payload.
- Not tested interactively in a browser. The pages were loaded in headless Edge with `--dump-dom` against the running service (queue, decision panel, timeline, map and a hospital card rendered for confirmed, dispatched and at-hospital states; no page console errors seen). Button clicks, keyboard navigation, the reconnect backoff, the sequence-gap resync, the matrix_off note and the export download were not exercised in a browser.

## Accessibility choices
- Base type 18 px, black on white, a 2 px border on every control, visible 4 px focus outline.
- Colour is never the only signal: alert level and crew priority carry a shape and the word (square, triangle, circle, question mark), waiting rows carry "unconfirmed for ..." and an OVERDUE marker, the connection chip says LIVE or STALE, map markers differ by fill and by text.
- All actions are real buttons or selects; no hover-only controls. Each state shows one highlighted primary action. Consequential actions print what they will do directly under the button instead of opening a modal.
- Wording: "assumed T2" for every named hospital, "tier", "assumed-capable", "free-flow estimate" for every drive time, no hospital ranking.
