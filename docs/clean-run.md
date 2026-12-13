# Clean-run result

Produced by `python theme3/scripts/clean_run.py` on 2026-12-13 (this machine, not a second one). The ZIP is built, extracted to a temp folder, installed into a new venv, tested and run.

| step | result | seconds | detail |
|---|---|---|---|
| build ZIP (and check_clips) | PASS | 22.2 | 4.7 MB |
| extract to temp folder | PASS | 0.4 | 143 files |
| create venv | PASS | 32.8 | Python 3.12.0 (from Python312) |
| pip install requirements | PASS | 68.2 | no torch or xgboost |
| run tests in the ZIP | PASS | 19.8 | 90 passed, 1 warning in 14.27s |
| check scripts in the ZIP | PASS | 3.4 | check_clips and check_firewall pass |
| start service | PASS | 3.0 | health ok after 3.0 s (gate S-11: 30 s) |
| replay a sample event | PASS | 1.2 | replayed 1 event; proposal capable_within_caps via precomputed |
| operator and hospital pages | PASS | 0.3 | banner present on both screens |
| failure demo (matrix_off) | PASS | 0.1 | matrix_off -> straightline -> precomputed |

**Overall: PASS** (151 s total). A run on a second machine or a fresh user profile is still to be done.
