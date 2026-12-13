# SLO gate results (Day 7)

MEASURED on one machine, loopback, SQLite, the real service started by `theme3/scripts/slo_check.py` (a demo build: one user, tens of events). With this few samples a maximum is not a p99. Replayed and synthetic events. Not a performance claim for any deployment.

| gate | what is timed | target | n | p50 (ms) | max (ms) | within target | result |
|---|---|---|---|---|---|---|---|
| S-1 | POST of an event until `incident.created` is received on `/ws/t3` | every sample within 2 s (spec: 99%) | 30 | 23.2 | 73.6 | 30 of 30 | PASS |
| S-2 | POST of confirm until `assignment.proposed` is received | every sample within 1 s (spec: 99%) | 30 | 38.1 | 139.7 | 30 of 30 | PASS |
| S-6 | events posted during a 30 s database lock, retried by the replay client | 0 lost, 0 duplicated | 5 | n/a | n/a | 5 rows, 5 incidents | PASS |

S-1 is the time to receive the message on a WebSocket client, not to paint it in a browser. Details of S-6: {"outage_s": 30.0, "posted": 5, "accepted_responses": 5, "event_rows": 5, "incidents": 5, "new_rows_total": 5, "recovered_after_s": 37.0, "pass": true}.
