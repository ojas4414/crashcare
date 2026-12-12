# Evaluation and demo clips register

Rule (Ojas, 2026-12-12): every clip is listed here with where it came from and its licence. Anything with an unverified source or licence is **excluded from the demo and the video** until confirmed. Fallback: synthetic or self-recorded clips. Public crash videos show real victims: evaluation only, never shown unblurred.

State on 2026-12-12: **no clips have been collected.** `eval/` does not exist yet (Day 3, ml-cv-engineer), and the detection pipeline repo `../video-platform` is not cloned, so its origin, licence and commit are unrecorded.

| ID | File | Source (URL, uploader, date accessed) | Licence | Content (crash / normal / night / rain) | Used for (eval / demo / video) | Status |
|---|---|---|---|---|---|---|
| | | | | | | |

Status values: `confirmed` (licence read and allows use), `unverified` (excluded from demo and video), `own` (self-recorded), `synthetic`.

## Fallback if nothing is confirmed
- Self-recorded clips (staged, no real casualties) and synthetic clips (rendered or simulated scenes), both marked `own` / `synthetic` and disclosed as such in the README.
- Replay pre-labelled CrashEvent JSON (docs/architecture.md), disclosed as replayed.

## Other items to record here
- `video-platform`: origin, licence, commit hash used.
- Detector weights and code licences (for example any Ultralytics/YOLO licence terms) before use.
