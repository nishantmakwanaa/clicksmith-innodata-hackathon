# ClickSmith Validation & Provenance Evidence Report

- **Run ID:** `20261205T071236Z-1e33b6`
- **Created At (UTC):** `2026-12-05T07:12:36.994747+00:00`
- **ClickSmith Version:** `0.1.0`
- **Source Repository:** https://github.com/pallets/click
- **Baseline Commit SHA:** `08b803cf32ceb2ae6a772c62d5da42757a897d44`
- **Checkout Clean:** `True`
- **Provider Mode:** `offline-deterministic`
- **Python / Git / Harbor / Pytest:** `3.12.10` | `git version 2.55.0.windows.3` | `0.25.0` | `pytest 9.2.0`
- **Docker / Daemon Running:** `Docker version 29.6.2, build dfc4efb` | `False`

## Inventory Summary

- **package_name:** `click`
- **source_module_count:** `17`
- **total_source_lines:** `12823`
- **public_export_count:** `65`
- **test_file_count:** `43`
- **total_test_cases:** `627`
- **doc_file_count:** `39`

## Upstream Baseline Test Suite

- **Summary:** `2544 passed, 108 skipped, 31000 deselected, 1 xfailed in 5.85s` (exit code `0`)
- **Counts:** passed=2544, failed=0, skipped=108, xfailed=1, deselected=31000

## Candidate Novelty & Overlap Decisions

| Task ID | Decision | Overlap Score | Rationale |
|---|---|---:|---|
| `declarative-option-constraints` | **ACCEPT** | 0.12 | Accepted (overlap_score=0.12): genuinely novel bounded feature extending Click without duplicating existing APIs. |
| `command-lifecycle-hooks` | **ACCEPT** | 0.12 | Accepted (overlap_score=0.12): genuinely novel bounded feature extending Click without duplicating existing APIs. |
| `context-config-profiles` | **ACCEPT** | 0.12 | Accepted (overlap_score=0.12): genuinely novel bounded feature extending Click without duplicating existing APIs. |
| `layered-config-loader` | **ACCEPT** | 0.12 | Accepted (overlap_score=0.12): genuinely novel bounded feature extending Click without duplicating existing APIs. |
| `command-typo-suggestions` | **REJECT** | 1.00 | Rejected by novelty gate (overlap_score=1.00): baseline already implements NoSuchCommand (src/click/exceptions.py), NoSuchCommand (src/click/__init__.py), get_close_matches (src/click/exceptions.py). |
| `auto-envvar-prefix-support` | **REJECT** | 1.00 | Rejected by novelty gate (overlap_score=1.00): baseline already implements auto_envvar_prefix (src/click/core.py), allow_from_autoenv (src/click/core.py). |

## Packaged Harbor v0.25.x Tasks

| Task ID | Schema Valid | Harbor Lint | Patch SHA-256 (prefix) | Package Path |
|---|---|---|---|---|
| `declarative-option-constraints` | `True` | PASS | `272028ea8991` | `generated_tasks/declarative-option-constraints` |
| `command-lifecycle-hooks` | `True` | PASS | `2f7c361754cd` | `generated_tasks/command-lifecycle-hooks` |
| `context-config-profiles` | `True` | PASS | `e7a4284667af` | `generated_tasks/context-config-profiles` |
| `layered-config-loader` | `True` | PASS | `9920bf1c8742` | `generated_tasks/layered-config-loader` |

## Task Validation Outcomes

| Task ID | Baseline F2P | Oracle F2P | Oracle P2P | Mutation Killed | Repeatability | Harbor Nop | Harbor Oracle | Local Gate |
|---|---|---|---|---|---|---|---|---|
| `declarative-option-constraints` | fail 6/6 | pass 6/6 | pass 858/858 | YES (5 failed) | `True` | blocked (reward=None) | blocked (reward=None) | **PASS** |
| `command-lifecycle-hooks` | fail 4/4 | pass 4/4 | pass 135/135 | YES (2 failed) | `True` | blocked (reward=None) | blocked (reward=None) | **PASS** |
| `context-config-profiles` | fail 4/4 | pass 4/4 | pass 185/185 | YES (1 failed) | `True` | blocked (reward=None) | blocked (reward=None) | **PASS** |
| `layered-config-loader` | fail 4/4 | pass 4/4 | pass 53/53 | YES (2 failed) | `True` | blocked (reward=None) | blocked (reward=None) | **PASS** |

## Overall Verdict

- **Accepted Tasks:** 4 / 6 evaluated
- **Local Quality Gates (Baseline, Oracle, Regression, Mutation, Repeatability, Harbor Lint/Schema):** `PASS`
- **Live Harbor Container Trials (`nop` + `oracle`):** `BLOCKED / NOT RUN`

### Recorded Blockers

- Harbor nop: Docker daemon unavailable for Harbor container trial: failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
- Harbor oracle: Docker daemon unavailable for Harbor container trial: failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
