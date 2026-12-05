# ClickSmith — Verified Coding Task Factory

**Innodata AI Hackathon 2026 · Coding Task Factory challenge**

ClickSmith is a validation-first Python pipeline that generates genuinely novel, repository-grounded feature-development coding tasks from a pinned open-source repository, packages them strictly to the **Harbor v0.25.0** schema (`schema_version = "1.4"`), and validates them with baseline fail-to-pass, oracle pass-to-pass, regression, repeatability, and behavior-sensitivity mutation checks.

## Architecture & Repository Layout

```text
clicksmith-innodata-hackathon/
├── README.md
├── ANTIGRAVITY_MASTER_PROMPT.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── config.example.yaml
├── src/clicksmith/
│   ├── cli.py                    # Typer CLI: doctor, inspect, generate, package, validate, report, run-all
│   ├── config.py                 # YAML/env config loader & challenge repository allowlist
│   ├── errors.py                 # Explicit domain exceptions
│   ├── git_ops.py                # Isolated clones, 40-char SHA pinning, dirty-tree rejection, isolated worktrees
│   ├── models.py                 # Pydantic v2 models for inventory, candidates, specs, validation, reports
│   ├── security.py               # Path containment, secret redaction, array-only subprocess runner
│   ├── llm/provider.py           # Offline-deterministic & env-only OpenAI-compatible provider abstraction
│   ├── repository_analysis/      # AST source/API/test inventory & multi-signal novelty/overlap gate
│   ├── task_generation/          # Candidate review, non-leaky specs, unified-diff patches, F2P/P2P tests
│   ├── harbor/                   # Harbor v0.25.0 TaskConfig v1.4 packaging, lint, and trial runner
│   ├── validation/               # Baseline, oracle, regression, mutation, repeatability, and quality gates
│   └── reporting/                # Provenance-rich JSON & Markdown evidence reports
├── generated_tasks/              # Validated Harbor v0.25.0 task packages (4 accepted tasks)
├── reports/                      # Latest and per-run evidence_report.{json,md}
├── tests/                        # 17 unit & integration tests for ClickSmith
├── examples/                     # Labeled sample fixture data
├── docs/
│   ├── DEMO_GUIDE.md
│   ├── SOLUTION_DECK_DRAFT.md
│   ├── demo/                     # Live demo MP4 recorder (record_demo_video.py)
│   └── solution_deck/            # Editable deck metadata, chart assets, build_deck.py & verify_pdf.py
└── submission/
    ├── ClickSmith_Solution_Deck.pdf
    └── ClickSmith_Demo_Video.mp4
```

## Prerequisites & Setup

- Python 3.11+ (verified on Python `3.12.10`)
- Git (verified on `git version 2.55.0.windows.3`)
- Harbor `0.25.0` (`harbor==0.25.0`)
- Docker Desktop / Engine (required only for live containerized `harbor run -a nop` and `harbor run -a oracle` trials)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install -e ".[harbor,dev,deck]"
```

Optional environment configuration (never commit `.env` or real keys):

```powershell
Copy-Item .env.example .env
```

Without an LLM API key, ClickSmith automatically runs in `offline-deterministic` mode using AST repository analysis and deterministic task blueprints, and explicitly labels all outputs as `offline-deterministic`.

## CLI Commands (Verified)

```powershell
# Check Python, Git, Pytest, Harbor, Docker, and provider readiness
.\.venv\Scripts\clicksmith.exe doctor

# Stage-by-stage execution
.\.venv\Scripts\clicksmith.exe inspect
.\.venv\Scripts\clicksmith.exe generate
.\.venv\Scripts\clicksmith.exe package
.\.venv\Scripts\clicksmith.exe validate
.\.venv\Scripts\clicksmith.exe report

# Or orchestrate the full end-to-end pipeline
.\.venv\Scripts\clicksmith.exe run-all
```

See [docs/DEMO_GUIDE.md](./docs/DEMO_GUIDE.md) for the full walkthrough.

## Verified Results (`pallets/click`)

- **Approved Source:** `https://github.com/pallets/click`
- **Pinned Full Baseline SHA:** `08b803cf32ceb2ae6a772c62d5da42757a897d44`
- **Codebase Inventory:** 17 source modules (12,823 LOC), 65 public exports, 43 test files (627 AST test cases), 39 doc files
- **Upstream Baseline Suite:** `2544 passed, 108 skipped, 31000 deselected, 1 xfailed` (exit code `0`)
- **Harbor Version:** `0.25.0` (`schema_version = "1.4"`, `verifier.environment_mode = "separate"`, `artifacts = ["/app"]`)
- **Provider Mode:** `offline-deterministic`

### Candidate Novelty Gate (4 Accepted, 2 Rejected)

| Task ID | Decision | Overlap Score | Status |
|---|---|---:|---|
| `declarative-option-constraints` | **ACCEPT** | 0.12 | Local Gate **PASS** · Harbor Lint **PASS** · Mutant Killed (5 failed) |
| `command-lifecycle-hooks` | **ACCEPT** | 0.12 | Local Gate **PASS** · Harbor Lint **PASS** · Mutant Killed (2 failed) |
| `context-config-profiles` | **ACCEPT** | 0.12 | Local Gate **PASS** · Harbor Lint **PASS** · Mutant Killed (1 failed) |
| `layered-config-loader` | **ACCEPT** | 0.12 | Local Gate **PASS** · Harbor Lint **PASS** · Mutant Killed (2 failed) |
| `command-typo-suggestions` | **REJECT** | 1.00 | Rejected: overlaps existing `NoSuchCommand` + `get_close_matches` in `src/click/exceptions.py` |
| `auto-envvar-prefix-support` | **REJECT** | 1.00 | Rejected: overlaps existing `auto_envvar_prefix` / `allow_from_autoenv` in `src/click/core.py` |

### Validation Summary & Known Blockers

- **Local Isolated Quality Gates (4/4 PASS):** All 4 accepted tasks failed on unmodified baseline for the intended missing-feature reason (18/18 F2P failures), applied cleanly on fresh isolated baseline copies, passed 18/18 feature tests and 1,231/1,231 targeted regression tests, killed 4/4 semantic mutations, passed repeatability re-checks, and passed `harbor lint` with 0 findings.
- **ClickSmith Project Checks:** `pytest tests -v` (17 passed), `ruff check src tests` (All checks passed), `mypy src` (0 issues across 31 files).
- **Live Harbor Container Trials (`harbor run -a nop` / `-a oracle`):** **BLOCKED** in this environment because the Windows Docker Desktop service (`com.docker.service` / `dockerDesktopLinuxEngine`) was stopped and requires elevation/desktop session startup. ClickSmith attempted both trials, recorded `status="blocked"` and `reward=None` honestly in [reports/evidence_report.json](./reports/evidence_report.json) and [reports/evidence_report.md](./reports/evidence_report.md), and never fabricated container scores.

## Solution Deck PDF & Demo Video

- **Solution Deck PDF:** [submission/ClickSmith_Solution_Deck.pdf](./submission/ClickSmith_Solution_Deck.pdf) (12 slides, `0.200 MB` < 5 MB limit)
- **Editable Deck Source:** [docs/solution_deck/slides.yaml](./docs/solution_deck/slides.yaml) and [docs/solution_deck/build_deck.py](./docs/solution_deck/build_deck.py)
- **Demo Video (MP4):** [submission/ClickSmith_Demo_Video.mp4](./submission/ClickSmith_Demo_Video.mp4) (`1280x720`, `7.15 MB`, live execution recording of `doctor`, `run-all`, `harbor lint`, `pytest`, `ruff`, `mypy`, and `verify_pdf.py`)
- **Demo Video (Google Drive):** [Watch Demo Video on Google Drive](https://drive.google.com/file/d/17kqIFw5UDGHHVRg1KrfZOX0zhNvDfjy7/view?usp=sharing)
- **Demo Recorder Script:** [docs/demo/record_demo_video.py](./docs/demo/record_demo_video.py)

Rebuild and verify the PDF from the latest evidence report:

```powershell
.\.venv\Scripts\python.exe docs\solution_deck\build_deck.py
.\.venv\Scripts\python.exe docs\solution_deck\verify_pdf.py
```

Re-run all commands live and regenerate the demo video (`opencv-python` + `pillow`):

```powershell
python docs\demo\record_demo_video.py
```

## Troubleshooting

- **Docker daemon unavailable (`dockerDesktopLinuxEngine` not found):** Start Docker Desktop with the Windows service running, then re-run `.\.venv\Scripts\clicksmith.exe validate`.
- **Live LLM mode:** Set `CLICKSMITH_PROVIDER_MODE=live` and export `OPENAI_API_KEY` (or `CLICKSMITH_API_KEY`) in your environment before running `clicksmith`.

## References

- [Click](https://github.com/pallets/click)
- [Harbor documentation](https://harborframework.com/)
- [Antigravity master implementation prompt](./ANTIGRAVITY_MASTER_PROMPT.md)
- [Evidence report (Markdown)](./reports/evidence_report.md)
