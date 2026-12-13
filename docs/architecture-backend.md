# CrashCare backend details: tables, idempotency, WebSocket, replay, retention

Owner: backend-distributed-systems. Version 1, 2026-12-12 (Day 2). Status: proposed; Ojas to confirm.
Builds on [architecture.md](architecture.md) (confirmed by Ojas 2026-12-12; this file does not change it). Section numbers "A-n" below refer to that file. Labels as in `docs/problem.md`: SIMULATED, ASSUMPTION, DERIVED, MEASURED. Anything marked **(unsure)** needs a check on Day 3.
Documentation only; no implementation code. Each decision uses: option, trade-off, choice, reason.

## 0. Ground rules for the whole backend

| Rule | Reason |
|---|---|
| One uvicorn worker, one process. | Hubs, `seq` counters, the demo clock and the ingest lock live in memory. Two workers would split them. A one-person demo does not need more. |
| Route handlers are `async def` and call the blocking DB layer directly. | The alternative (threadpool plus `call_soon_threadsafe` for broadcasts) adds a failure class for no gain. Cost: the loop stalls for one commit (a few ms on SQLite; **not measured**, measure on Day 3). Fine below about 10 events/s; the demo sends fewer than 1/s. |
| Write the DB first, broadcast after commit. | A client never sees state that was rolled back. If the process dies between commit and broadcast, clients recover through snapshot (section 3). |
| One write transaction per request, one commit. | Incident row, timeline row, assignment and ambulance claim change together or not at all. |
| `t3_timeline` is the audit trail and is append-only; `t3_incidents` is the current state, written in the same transaction. | Full event sourcing (derive state by replay) is the purist option; it costs a rebuild path and a fold function. Choice: materialised state plus append-only log, with a check on Day 7 that folds the timeline and compares it with `t3_incidents.status`. Reason: audit for free, minimal code. |

## 1. Tables (Postgres and SQLite, via a `theme3/db.py` mirroring ClearPath's `_conn()`, `PH`, `_SERIAL`)

Conventions, chosen so one DDL string works on both:
- Ids are `TEXT`. Timestamps are `TEXT` in a fixed-width UTC format with milliseconds and `Z` (`2026-12-12T10:15:30.123Z`), so string order equals time order and a round trip is exact. ClearPath uses `TIMESTAMP`; that differs between the two engines on read-back, so it is not copied.
- Booleans are `INTEGER` 0/1. JSON is `TEXT` (not JSONB: SQLite has none). Only fields we filter on get their own column; everything else stays in `doc`.
- Auto ids use `_SERIAL`. Idempotent insert is `INSERT ... ON CONFLICT DO NOTHING`, then read `rowcount` (1 = new, 0 = duplicate). Postgres 9.5+ and SQLite 3.24+ both support it **(unsure: check `sqlite3.sqlite_version` of the Python 3.12 venv on Day 3)**.
- Optimistic update is `UPDATE ... SET version = version + 1 WHERE incident_id = ? AND version = ?`; `rowcount` 0 means conflict.
- Differences to fix vs ClearPath's `db.py` (not edited; mirrored with changes): connections are closed explicitly (its `with _conn()` commits but never closes); SQLite opens in WAL mode with a 5 s busy timeout; `init_db()` is idempotent (`CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`).

### t3_events (append-only: every CrashEvent, and every operator-entered call, as received)
| Column | Notes |
|---|---|
| `idem_key` PK | `event_id` for live events; `run_id:event_id` for replayed events (section 2.1) |
| `event_id` | raw id from the detector or `call-<uuid>` for manual entries |
| `replay_run` | null for live; run id for replays |
| `source` | "camera", "call", "atms" |
| `incident_id` | set in the same transaction; the incident it created or merged into |
| `disposition` | "created", "merged", "related" (section 2.2) |
| `camera_id`, `point_id` | for the merge query |
| `event_ts`, `detected_at` | from the event, after replay rebasing |
| `received_at` | server clock; `received_at - detected_at` is stored in `doc.skew_s` (the camera clock can be wrong, and T0 comes from it) |
| `doc` | the validated event as JSON; no health data exists in it |
Indexes: `(incident_id)`, `(point_id, event_ts)`.

### t3_incidents (current state)
| Column | Notes |
|---|---|
| `incident_id` PK | "INC-" + 6 uppercase hex from uuid4 (readable on video; the PK catches the 1-in-16M collision) |
| `version` | integer, starts 1 |
| `status` | state machine of A-4.2 plus REJECTED |
| `level`, `source`, `point_id`, `ambulance_id`, `destination_id` | filterable copies of fields in `doc` |
| `last_event_ts` | `ts` of the latest merged camera event; anchor for the merge window |
| `created_at`, `updated_at` | server clock |
| `doc` | full Incident dict of A-4.2 (`ts`, `override_log`, flags, `simulated_motion`) |
Indexes: `(status)`, `(point_id, last_event_ts)` for merge lookup, `(created_at)`. The service keeps `doc` and the columns in step in one function; the columns are never the source for fields not listed here.

### t3_timeline (append-only; never updated or deleted by the app)
`id` (`_SERIAL`) PK, `incident_id`, `at` (server clock), `kind` ("created", "merged", "related", "confirmed", "rejected", "assignment.proposed", "assignment.accepted", "assignment.overridden", "assignment.superseded", "status", "level_changed", "conflict", "snapshot.expired", "handoff", ...), `actor` ("detector", "operator:<name>", "demo_clock", "retention", "system"), `from_status`, `to_status`, `version` (incident version after the change), `data` (small JSON: reason text, the `ts` field set, `sim: true` for demo-clock steps). Index `(incident_id, id)`.
Never in `data`: Stage-2 health data, tokens, snapshot content. The metric helpers (M1-M3) read `t3_incidents.doc.ts`; the timeline shows who and when.

### t3_assignments
`assignment_id` PK ("ASG-" + incident id suffix + "-" + n), `incident_id`, `n` (1, 2, ... per incident), `stage` ("provisional", "final"), `status` ("proposed", "accepted", "overridden", **"superseded"**), `ambulance_id`, `created_at`, `updated_at`, `doc` (the full Assignment of A-4.5, including the tier and `tier_label` of the hospitals as used at that moment, so the audit does not depend on later seed changes). Indexes: `(incident_id, n)` unique, and a partial unique index on `(incident_id, stage) WHERE status = 'accepted'` as a second guard (supported by both engines) so a bug cannot create two accepted assignments for one incident and stage; the state machine plus the `version` check are the first guard (section 2.3). "superseded" is my addition (see section 9): a system recomputation replaced a proposal; "overridden" stays human-only.

### t3_ambulances (mutable state; loaded from `data/ambulances.csv` if the table is empty)
`ambulance_id` PK, `base_id`, `name`, `kind`, `point_id`, `lat`, `lon`, `source` (synthetic or citation), `state` ("free" or "busy"), `incident_id` (null when free), `updated_at`. Index `(state)`. The claim is a conditional update (section 2.4).

### Hospitals: no table (decision)
- Options: (a) `t3_hospitals` rebuilt from CSV at each start; (b) in-memory dicts from `data/hospitals_nh65.csv` plus the optional overlay (read-only).
- Trade-off: (a) gives SQL joins and a place for tokens, but makes a second copy that can drift from the CSV, which A-3 says is authoritative. (b) has one source, and no joins are needed (497 rows, lookups by id).
- Choice: (b). The audit need is covered because each Assignment stores the tier and `tier_label` it used.
- Tokens are not stored: token = first 16 hex chars of `sha256(HOSPITAL_TOKEN_SALT + hospital_id)`; the salt defaults to a demo value written in the README (ASSUMPTION: demo-grade, not security).

### t3_access_log (hospital channel and snapshot access; append-only)
`id` (`_SERIAL`) PK, `at`, `channel` ("hospital", "snapshot"), `actor_id` (hospital id, or "operator"), `kind` ("connect", "disconnect", "denied", "snapshot_fetch", "stage1_sent", "stage2_sent", "stage2_cancelled", "image_view"), `incident_id` (nullable), `conn_id` (random per connection, so connect and send rows can be matched without an IP), `detail` (JSON: for Stage-2, the field names, byte count and first 12 hex of the payload's sha256). Indexes `(at)`, `(actor_id, at)`.
Stage-2 values, the token and IP addresses are never written. Denied attempts log the claimed hospital id and `conn_id` only.

### t3_handoff (outbox for the 108/112 stub)
`handoff_id` PK ("<incident_id>:<n>"), `incident_id`, `created_at`, `payload` (JSON, section 5.2), `status` ("logged", "delivered", "failed"), `attempts`, `last_error`, `next_try_at`, `delivered_at`. Index `(status, next_try_at)`.

### t3_snapshots (what the retention job reads)
`snapshot_ref` PK, `incident_id`, `idem_key`, `created_at`, `hold` (0/1, set to 1 when the incident is confirmed), `deleted_at`, `delete_reason`. Index `(hold, deleted_at, created_at)`.

### t3_replay_runs
`run_id` PK, `started_at`, `speed` (float), `source_dir`, `n_posted` (updated by counting events). Written on the first event that carries the run headers.

## 2. Idempotency, merge and conflicts

### 2.1 Same event twice, and replay re-runs
- Options: (a) dedupe on `event_id` only; (b) `event_id` plus a replay run id; (c) wipe the DB before every replay.
- Trade-off: (a) makes a second demo take a silent no-op, because the file ids repeat. (c) loses the idempotency demonstration and any evidence from the earlier run. (b) keeps both.
- Choice: (b). `POST /t3/events` computes `idem_key` = `event_id`, or `run_id:event_id` when the request has the header `X-Replay-Run`. A repeat of the same key returns 200 with the existing incident and `duplicate: true`, and changes nothing (no version bump, no timeline row, no broadcast). A default `replay.py` run generates a fresh run id; `--run <id>` repeats an old one, which is the resume-after-crash path and the idempotency proof. If `replayed` is true but the header is missing, the key stays `event_id` (a double replay is then harmless).
- This is the exactly-once-in-effect pattern: at-least-once delivery by the client (retries with the same key), idempotent processing by the primary key. No separate replayed-ids table: `t3_events` holds them, and `t3_replay_runs` records the runs.
- `POST /t3/incidents` (operator call entry) also needs a key, otherwise a double click makes two incidents: the dashboard form generates a `client_request_id` once per form and sends it as `event_id` (`call-<uuid>`).

### 2.2 Do nearby camera events merge into one incident? Decision
- Options: (a) never merge; the operator merges by hand. (b) Merge automatically on a time and distance window. (c) Merge only when the window rule holds and the incident is still open; otherwise create a new incident with a "related" link.
- Trade-off: A false merge can hide a second crash, which is the worse error. A missed merge costs the operator one extra click and risks a second ambulance, but a human confirms every camera incident anyway. The repeated-emission case (one camera firing several times on one crash) is likelier than two cameras seeing one crash, and without merging it floods the operator (the operator-time cost; not measured in v1).
- Choice: (c). A camera event merges into an existing incident when all hold:
  1. the incident is camera-sourced and not CLOSED or REJECTED (REPORTED through TRANSFER all count: after dispatch, a new detection at the scene is almost surely the same scene, possibly the ambulance's own lights);
  2. `|km difference| <= 1` crash point (same or adjacent point; cameras on different points can see one crash, ASSUMPTION);
  3. the event `ts` is within **W = 120 s** of the incident's `last_event_ts` (frame time, not arrival time, so replay speed does not matter; section 4).
- W = 120 s is an **ASSUMPTION** with no evidence behind it. It is not derived from the measured pipeline latency L or from camera spacing, which we do not know. It is one constant (`MERGE_WINDOW_S`; 0 disables merging), reported in the README, and swept in testing with two cameras on a synthetic clip. The anchor is the latest event, so a crash that keeps triggering stays one incident; the cost is that a distinct crash at the same spot inside the window merges too (accepted; the incident then shows the event count).
- A new event within W of a **REJECTED** incident at the same place does **not** merge. It creates a new incident with `related_incident_id` and a banner "rejected 40 s ago", so a real crash is never silenced by an earlier mistaken reject. Cost: repeated false alarms cost repeated clicks; this cost is not measured in v1.
- A merge sets `disposition = "merged"` on the event row, adds a timeline row, raises `doc.event_count`, updates `last_event_ts`, bumps `version`, and broadcasts `incident.updated`. It never changes `t_report` or `t0` (the first event stays the earliest-evidence anchor; for M1 the earlier of the two frame timestamps would be better, so a merged event with an earlier `ts` lowers `t0`; ASSUMPTION that clocks agree). Camera level stays UNKNOWN or P2 (P2 wins). No un-merge in v1: the operator rejects and re-enters (listed in README limitations).
- Calls (`source = "call"`) never auto-merge; the operator sees open incidents and decides.
- Find-or-create runs under one `asyncio.Lock` in one transaction, which is enough for one process. A second worker would need a unique index; that is why section 0 fixes one worker.

### 2.3 Operator actions and `version` (two operators, one incident)
- Options: (a) require `version` and answer every mismatch with 409; (b) last write wins; (c) transitions guarded by the state only, `version` only for field edits.
- Trade-off: (b) loses an override silently. (a) is strict but makes a double click or a retry fail even though the intended effect already happened. (c) leaves two code paths.
- Choice: (a), with one rule that makes retries safe. Every mutating call (`confirm`, `reject`, `assignment/accept`, `assignment/override`, `advance`, level edit) sends `version`. The `UPDATE ... WHERE version = ?` decides:
  - rowcount 1: applied; the response is the new incident.
  - rowcount 0 and the incident is **already in the requested target state**: 200 with `already_applied: true` (same intent, for example a double click or two operators confirming).
  - otherwise: 409 `{"error": "version_conflict", "current": <incident>}`. The dashboard re-renders from `current` and shows who changed it from the timeline. Nothing is retried automatically, because the second operator may now disagree. A `conflict` timeline row is written (who lost, what they tried).
- `advance` by the demo clock and by the operator button go through the same function, so a race between them gives `already_applied`, not a double step.

### 2.4 Two incidents compete for one ambulance (checklist e)
- Options: (a) check `state = free` in Python, then write; (b) conditional update at accept time.
- Trade-off: (a) has a window between check and write (two accepts both read "free"). (b) is atomic in one statement on both engines.
- Choice: (b). `assignment/accept` runs in one transaction: `UPDATE t3_ambulances SET state='busy', incident_id=? WHERE ambulance_id=? AND state='free'`. If rowcount is 0, the transaction rolls back and the service re-runs `assign()` on the remaining free ambulances, stores a new proposal (the old one becomes "superseded"), and returns 409 `ambulance_taken` with the new proposal. The operator sees the new ETA before accepting. T_dispatch is set only after the claim succeeded. The ambulance is released (`free`) when the incident reaches CLOSED or REJECTED; a REJECTED incident that had no accepted assignment holds none.

### 2.5 The other checklist items
- (a) Same event twice: section 2.1; identical result, no new side effects.
- (b) DB down for 30 s: `POST /t3/events` and operator calls return 503 with `Retry-After: 5` and write nothing; the hub broadcasts nothing (nothing committed). `replay.py` and the dashboard retry with backoff using the same key, up to 60 s in total (ASSUMPTION), so the 30 s outage ends with each event processed once. No in-memory spool: a spool lost on restart would give a false "accepted". The dashboard shows a "database unavailable" banner from the failed call. Failure-table and SLO details belong to sre-reliability.
- (c) Dashboard WebSocket disconnects: section 3.
- (d) Dispatcher never acknowledges: in v1 `T_dispatch` is the operator's own accept (decided), so there is no separate crew ack. The unattended case is a REPORTED incident nobody confirms. Proposal (not decided): the dashboard shows "unconfirmed for N s" computed from `t_report` and plays a sound; no server timer, no escalation path in v1 (the SRE file sets N; A-11 lists it as unsure). Escalation to a second dispatcher or a phone call is out of v1 and goes in the README limitations.

## 3. WebSocket details (two channels, A-5)

Envelope is A-5's `{"type", "seq", "ts", "payload"}`; `ts` is the server send time (used to measure event-to-screen latency; same machine in the demo, so no skew).

| Topic | Options | Choice and reason |
|---|---|---|
| Hub instances | One hub with filtered delivery vs one `Hub` per channel key | One `Hub` for `/ws/t3`, and one per hospital id (created lazily). Each has its own `seq`, so a hospital client sees no gaps caused by other hospitals' messages. |
| Heartbeat | Protocol ping only vs application message | Both. uvicorn's protocol ping (default interval 20 s **(unsure: confirm the version's defaults)**) keeps proxies alive. Browsers cannot see protocol pongs, so the server also sends `{"type":"hb","seq":<last seq>,"epoch":...}` every 10 s without incrementing `seq`. The client treats 25 s without any message as dead, closes, and reconnects. |
| Per-client queue | Unbounded (ClearPath) vs bounded and drop vs bounded and disconnect | Bounded, `maxsize` 100 (ASSUMPTION; the demo sends a few messages per second), and **disconnect on full** with close code 1013. Dropping a message would create a hole that only `seq` reveals; a disconnect forces a snapshot, which is simple and correct. `ambulance.updated` is rate-limited to 1 per second per ambulance at the source so motion cannot fill queues. |
| Slow writer | `send` with no limit vs timeout | `send` wrapped in a 5 s timeout; a timeout drops that client. One stuck browser cannot hold the loop's attention (tail-latency rule: never let one slow consumer set the pace for all). |
| `seq` and epoch | Persist `seq` vs memory with an epoch | In memory, starts at 0, plus a random `epoch` id sent in `hello`, `snapshot` and `hb`. A new epoch (server restart) tells the client to throw away its state and take a snapshot. Persisting `seq` is not worth it for a demo. |
| Gap recovery | Resend from a log vs full snapshot | Full snapshot (open incidents, ambulances, current assignments; small). The client keeps messages that arrive during the fetch, then applies the snapshot and drops buffered messages with `seq <= snapshot.seq`. The server reads `seq` and the state with no `await` in between, so they are consistent in one thread. Same path on first connect (the `snapshot` message is the same payload), after a gap, after a hb showing a higher `seq`, and after reconnect. Cost: no replay of missed history; the timeline per incident (`GET /t3/incidents/{id}`) has it. |
| Reconnect | Fixed delay vs backoff | Backoff 1, 2, 4, then 10 s maximum, with random jitter (ASSUMPTION values), then snapshot. |
| Hospital token | Query token vs subprotocol vs header | Query `?token=` as A-5 fixes (a browser WebSocket cannot set headers). Checked before `accept`: a bad token or unknown hospital id closes the handshake with 1008 (HTTP 403) and writes a `denied` row. Cost: the token appears in the URL, so uvicorn runs with `--no-access-log` for the demo and the app writes its own access log without query strings. Demo-grade (ASSUMPTION); real auth is out of scope (README limitation). `/ws/t3` has no auth in v1; it carries no health data. |
| Hospital snapshot | none | `GET /t3/hospital/{id}/snapshot?token=` (added; A-5 lists only `/t3/snapshot`). It rebuilds Stage-1 pre-alerts from `t3_incidents` and `t3_assignments`, and logs `snapshot_fetch`. |
| Stage-2 storage | Table vs memory only | Memory only, per hospital hub (cleared on `prealert.cancelled`, on CLOSED, and on restart). In the demo the values are scripted and SIMULATED, but no health data touches disk, the timeline or the handoff log, and nothing needs deleting. Cost: a restart loses a live Stage-2; the operator re-sends it. |

What is logged:
- Table `t3_access_log`: hospital connects, disconnects, denials, snapshot fetches, Stage-1 and Stage-2 sends (field names, size, hash prefix; never values), and operator views of confirmed-incident snapshots.
- stdout only: counts of operator-channel clients, queue-full disconnects, heartbeat timeouts. No event content.
- Never logged anywhere: Stage-2 values, tokens, URLs with query strings, IP addresses.

Latency (budget from A-5/role file, MEASURED in the Day 6 replay): event received to `incident.created` on the screen, p50 and p99, from the envelope `ts` and the client receive time. Back-of-envelope estimate (ASSUMPTION, not measured): validation under 1 ms, one SQLite commit a few ms, queue put under 1 ms, local WebSocket send a few ms. Target at most 1 to 2 s; the margin is large, so the real risk is a stalled client, not the pipeline.

## 4. Replay speed and the demo clock

### 4.1 `replay.py`
- Options: (a) post events as fast as possible; (b) keep the original gaps; (c) original gaps divided by a speed factor.
- Choice: (c), `--speed` default 1. Order is by `ts`. Gap between consecutive events = (ts gap) / speed. It posts one event at a time, awaiting the response.
- Rebasing: all `ts` and `detected_at` are shifted by a constant so the first event's `ts` is "now minus L" (L = the event's own `detected_at - ts`, so MEASURED pipeline latency is preserved), and the gaps are divided by the same `speed`. Without rebasing, `t0` would be a date in the past and M1 would be meaningless; without dividing, `ts` would lie in the future of the arrival time at speed above 1.
- Headers: `X-Replay-Run: <run_id>` and `X-Replay-Speed: <speed>`. The server divides the merge window by the speed (W / speed), so two events that merge at speed 1 also merge at speed 10, and two that do not merge still do not. At speed 1 the demo and video behave exactly like the rule in section 2.2.
- Retries: on a connection error or a 5xx, wait 1, 2, 4 s (max 10 s) and retry the same key. Re-run safety is section 2.1. `POST /t3/demo/reset` (enabled only when `CRASHCARE_DEMO=1`, default 1 in the demo compose file) clears all `t3_` tables and reloads ambulances, for clean video takes.
- M1 for replayed events measures demo timing, not the simulator result; the dashboard labels the live timeline "demo timing, replayed" next to `simulated_motion`. Report numbers come only from the simulator (SIMULATED).

### 4.2 Demo clock (decided: flagged simulated ambulance clock, `simulated_motion`)
- Where it lives: a background asyncio task started in the app's lifespan, in a new `theme3/demo_clock.py` (not in A-3's layout; it is small and keeps `incidents.py` pure). It owns the speed, the pause flag and the per-incident leg timers in memory.
- What it moves: after `assignment/accept`, the incident gets `simulated_motion = true` unless the operator pressed advance buttons only. Legs, in order: dispatch to ON_SCENE (duration = the ambulance-to-scene ETA from `eta_matrix()`), then a scene wait, then (after the operator enters triage) TRANSPORTING to AT_HOSPITAL (duration = the scene-to-destination ETA). The scene wait is the simulator's scene-time parameter (section 2.4 of problem.md); this file invents no number.
- Time of simulated steps: the `ts` fields hold **incident time**, computed as previous `ts` + leg duration; the timeline `at` holds real server time. Reason: with a speed factor, wall time would show 14 "minutes" as a few seconds and ruin the durations on screen. The timeline rows for these steps carry `sim: true`, actor "demo_clock". Cost: `ts` may be later than `at` while the clock runs ahead; the UI shows durations from `ts` and the label "simulated".
- The clock never decides clinical content: it stops at ON_SCENE until the operator enters the triage colour, and Stage-2 is only ever typed or scripted by the operator.
- Speed and pause: `POST /t3/demo/clock {"speed": 60, "paused": false}` (default speed 60 = 1 real second per simulated minute, an ASSUMPTION for video pacing). Pause freezes all leg timers; the operator buttons still work and use the same `advance` function, so button and clock cannot double-step (section 2.3). On restart, in-memory leg timers are lost and the current leg restarts (accepted; demo only).
- Broadcast: `ambulance.updated` at most once per second per moving ambulance, with an interpolated position along the cached route and `simulated_motion: true`; positions are not stored in the DB.

## 5. Retention job and handoff stub

### 5.1 Snapshot retention
- Options: (a) delete on a timer from file age; (b) delete based on incident state through `t3_snapshots`; (c) lazy delete on read.
- Trade-off: (a) can delete a confirmed incident's snapshot before the hold is applied. (c) leaves files on disk until someone looks. (b) is explicit and auditable.
- Choice: (b). On `confirm`, one statement sets `hold = 1` for every snapshot of that incident, in the same transaction as the status change (merged events included). The job is an asyncio task in the lifespan: it runs at start and every 10 minutes (ASSUMPTION). It selects rows with `hold = 0`, `deleted_at IS NULL` and `created_at` older than `RETENTION_HOURS` (default 24; env override so a test can use 1 minute), unlinks the file (a missing file counts as done, so reruns are safe), then sets `deleted_at` and `delete_reason = "unconfirmed_or_rejected_24h"` and writes a `snapshot.expired` timeline row. The event row stays (metadata retention is a separate stated period; demo value: until reset; real value ASSUMPTION A13, set with the deployer). The dashboard shows "snapshot expired".
- Held snapshots are fetched through `GET /t3/snapshots/{ref}` only, which writes an `image_view` access-log row. Releasing a hold is manual SQL in v1 (README limitation). The snapshot is blurred by the detector before it is written; the backend stores what it is given and never reads raw video.
- An incident left REPORTED for over 24 h loses its snapshot and stays listed; it is not auto-closed.

### 5.2 Handoff stub (SIMULATED 108/112 integration)
- Options: (a) log line only; (b) outbox row plus optional webhook; (c) call the webhook inline on accept.
- Trade-off: (c) lets a slow or dead webhook delay or fail the operator's dispatch. (b) keeps dispatch independent and gives at-least-once delivery.
- Choice: (b), the outbox pattern. The `t3_handoff` row is written in the accept transaction. A background task sends rows whose `status` is "logged" or "failed" to `HANDOFF_WEBHOOK_URL` if set (2 s timeout, backoff, at most 5 attempts, ASSUMPTION), with the header `Idempotency-Key: <handoff_id>` so a receiver can drop repeats. A webhook failure never blocks or reverts dispatch. If no URL is set, the row stays "logged" (the demo path needs no network). A second handoff row (`n` + 1) is created when the operator overrides the destination.
- The payload is built from an explicit whitelist, never by copying the incident dict:

```
{schema_version, handoff_id, incident_id, sent_at, simulated: true, kind: "dispatch" | "update",
 source, location {point_id, km, lat, lon, label}, level, level_set_by, t0_basis,
 ts {t0, t_report, t_confirm, t_dispatch},
 ambulance {ambulance_id, name, kind, eta_to_scene_min},
 destination {hospital_id, name, tier, tier_label, eta_min, designated},
 nearest {hospital_id, eta_min}, eta_diff_min, transfer_flag, reason_code, reason, eta_source,
 text}
```
  `text` is a one-line human summary (place, level, ambulance, destination, ETA). Excluded: age band, sex, injuries, vitals (Stage-2), triage colour, `serious` (simulation ground truth), snapshots and clip refs, operator names, any token. A test builds a payload from an incident with Stage-2 values and asserts that no key outside the whitelist and no forbidden word appears.
- `simulated: true` is always present, so the stub cannot be mistaken for a real 108/112 message.

## 6. Decided items respected

| Decision (2026-12-12) | Where it shows here |
|---|---|
| Plain dicts, no pydantic | All tables store dict JSON in `doc`; validation stays in `contracts.py`. No new models. |
| `T_dispatch` = operator accepts | Set in the accept transaction after the ambulance claim (2.4); the handoff stub is the crew notification. |
| Manual incidents have no M1 outside simulation | `t0_basis` "operator_estimate" or `t_report` with M1 flagged "not measurable" (A-4.2); replayed-event M1 is labelled demo timing (4.1). |
| Demo ambulance clock simulated and flagged `simulated_motion` | Section 4.2. |
| Offline map without tiles | No backend part: the dashboard draws the stretch from `routes_demo.json`; snapshots and heartbeats need no external network. |
| Freeze at end of Day 7 | Section 7 order is the Day 3 to 6 build order; Day 7 holds only the timeline-fold check, the leak test for the handoff payload and the clean-ZIP run. |

## 7. Build order against the schedule (what to build first)
- Day 3: `db.py` with the tables of section 1, `POST /t3/events` with idempotency, `Hub` with `seq`, one plain page. Measure the commit time.
- Day 4: merge rule, confirm, assign accept with the ambulance claim, `version` and 409, snapshot endpoint, `replay.py` with run id and speed.
- Day 5-6: hospital hub with token and access log, Stage-1/Stage-2, demo clock, handoff outbox, retention job.
- Day 7: timeline-fold check, handoff leak test, queue-overflow test (stalled client), 30 s DB-down test with `replay.py` retries.

## 8. Open questions for Ojas (also in the report)
1. Merge rule: accept auto-merge into open incidents with W = 120 s (ASSUMPTION), same or adjacent point, rejected incidents not merged (section 2.2)? Alternative: never merge in v1.
2. Stage-2 held in memory only (lost on restart). Accept?
3. `--no-access-log` for uvicorn in the demo because the hospital token is in the URL. Accept?
4. Added: `t3_snapshots`, `t3_replay_runs`, `demo_clock.py`, "superseded" assignment status, `GET /t3/hospital/{id}/snapshot`, `POST /t3/demo/reset` and `/t3/demo/clock`. Accept as additions to A-3 and A-5?
5. Unconfirmed-alert indicator in the dashboard only (no server escalation in v1). Accept?

## 9. Disagreements with `docs/architecture.md`
- A-4.5 lists assignment status "proposed", "accepted", "overridden". I add "superseded" (system replacement after an ambulance claim fails). Without it, "overridden" would mean both a human and a system action, which corrupts the override audit.
- A-4.2 and `problem.md` 2.1 differ on T_dispatch: problem.md says "assigned and its crew is notified"; A-9 and the 2026-12-12 decision say operator accept. The decision wins; problem.md section 2.1 wording should be updated by the domain lead, otherwise the README and the metric definition disagree.
- A-5 gives one `seq` per hub with a single hospital endpoint; I use one hub (and one `seq`) per hospital id so gaps are detectable per client. This is an implementation of A-5, not a contract change.
- A-5 lists `/t3/snapshot` only; the hospital channel needs its own snapshot with token check (section 3).
- A-4.2 says `ts` fields are times; with the demo clock they are incident time and can be later than the real `at`. The UI must show them as simulated (4.2).
- A-10 asks for a `t3_events`, `t3_assignments`, `t3_timeline`, `t3_ambulances`, `t3_access_log`, `t3_handoff` set; I add `t3_snapshots` and `t3_replay_runs` and drop a hospitals table (section 1).
