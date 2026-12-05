# Antigravity Master Prompt — Build ClickSmith

You are the senior engineer implementing **ClickSmith — Verified Coding Task Factory** for the Innodata AI Hackathon's **Coding Task Factory** challenge.

Build a real, runnable, tested project in this repository. Do not stop at a plan, pseudocode, mock UI, or superficial scaffold. Inspect the workspace first, implement in phases, and keep the project runnable.

## 1. Mission and hard constraints

ClickSmith automates creation of high-quality **feature-development** coding tasks from a pinned open-source repository and packages them for **Harbor v0.25.x**.

The challenge instructions specify one of these source repositories:
- https://github.com/pallets/click
- https://github.com/colinhacks/zod
- https://github.com/open-source-parsers/jsoncpp

Start with **pallets/click** unless the official participant guide or verified challenge requirements direct otherwise. Verify the repository and baseline. Resolve the baseline to a real full 40-character commit SHA at runtime; never invent or hardcode one.

Use Harbor **v0.25.x**. Inspect the installed Harbor version, CLI help, official documentation, and working examples before generating task metadata or directory structures. Harbor's actual schema is authoritative. Do not guess field names, task layouts, CLI flags, or agent identifiers.

All outputs must be real: source code, task packages, tests, logs, and execution evidence. Never fabricate commit hashes, test results, Harbor run IDs/rewards, model usage, mutation outcomes, or screenshots. If Docker, Harbor, an API key, or another dependency is unavailable, report the blocker and preserve resumability. Do not silently substitute fake success.

## 2. Product and workflow

The pipeline must:
1. Clone/reuse an isolated checkout of the approved repository.
2. Pin and verify a clean baseline commit.
3. Analyze source, APIs, tests, docs, and useful history.
4. Propose candidate feature-development tasks.
5. Detect overlap with existing behavior and reject weak candidates.
6. Write precise task specifications and acceptance criteria.
7. Generate a reference implementation patch and feature tests.
8. Identify regression tests and preserve existing behavior.
9. Package each task in the exact Harbor v0.25.x format.
10. Run baseline/no-op and oracle validation.
11. Perform mutation/behavior-sensitivity checks.
12. Produce provenance-rich reports and demo-ready CLI output.

LLM output is a proposal, never proof. Tests and actual execution evidence determine acceptance.

## 3. Architecture

Use Python and clear module boundaries. Suggested layout:

```text
.
├── README.md
├── ANTIGRAVITY_MASTER_PROMPT.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── src/clicksmith/
│   ├── __init__.py
│   ├── cli.py
│   ├── config.py
│   ├── models.py
│   ├── git_ops.py
│   ├── repository_analysis/
│   │   ├── source_map.py
│   │   ├── api_inventory.py
│   │   ├── test_inventory.py
│   │   └── overlap.py
│   ├── task_generation/
│   │   ├── candidates.py
│   │   ├── specifications.py
│   │   ├── reference_patch.py
│   │   └── tests.py
│   ├── harbor/
│   │   ├── schema.py
│   │   ├── packaging.py
│   │   └── runner.py
│   ├── validation/
│   │   ├── baseline.py
│   │   ├── oracle.py
│   │   ├── mutation.py
│   │   └── quality_gates.py
│   └── reporting/
│       ├── evidence.py
│       └── render.py
├── templates/
├── tests/
├── examples/
├── generated_tasks/
└── reports/
```

You may improve the structure, but preserve separation of orchestration, analysis, generation, Harbor packaging, validation, and reporting. Use typed models, structured logs, deterministic serialization, explicit errors, and small testable functions.

## 4. Source checkout and provenance

Implement safe Git operations:
- Clone the approved source into a dedicated work directory.
- Verify the remote URL against the challenge allowlist.
- Resolve the selected ref to a full commit SHA and record it.
- Verify the checkout is exactly at that SHA and has no uncommitted changes.
- Record repository URL, ref, full SHA, timestamp, tool versions, and relevant configuration in a provenance manifest.
- Never run generated patches against a moving branch.
- Keep generation isolated from the user's primary working tree.
- Verify each patch applies cleanly in a fresh copy of the exact baseline.

## 5. Repository analysis and novelty

Analyze the real Click source before proposing tasks. Inspect package structure, implementation modules, public/internal APIs, tests and fixtures, docs/examples, option/environment/default-map/context/command/completion behavior, and relevant history.

Create a structured inventory. Compare each candidate against this inventory and existing behavior.

Investigate these initial ideas, but treat them as hypotheses—not guaranteed requirements:
1. Configuration profiles with explicit resolution semantics.
2. Declarative option dependency and conflict rules.
3. Structured command lifecycle events/hooks.
4. Layered configuration-file loading with deterministic merge semantics.
5. Context-aware command suggestions with configurable ranking.

Click already has significant option, environment variable, default-map, context, and completion functionality. Do not assume any idea is missing. Reject duplicates, vague tasks, bug fixes, external-service dependencies, or features that cannot be tested deterministically. Replace rejected ideas with genuinely novel bounded features discovered through analysis.

Aim for five distinct tasks only if five can be justified. Fewer high-quality tasks are better than padded or duplicate tasks.

For each candidate record title, user problem, inspected source/tests/docs, possible overlap, novelty rationale, scope/non-goals, complexity/risk, acceptance criteria, testability, and accept/reject decision.

## 6. Task specification

Every accepted task must be a realistic feature request, not a bug-fix prompt. The agent-facing instructions must not reveal the reference patch or exact implementation.

Include problem/context, expected behavior, API/CLI behavior where relevant, requirements, constraints, edge cases, compatibility expectations, non-goals, measurable acceptance criteria, and examples.

Avoid vague terms such as "better", "smart", "robust", or "support" unless defined in testable terms. Tasks must be bounded and independent.

## 7. Reference patches and tests

For every task:
- Generate a reference patch against the pinned baseline.
- Verify it applies cleanly in a fresh baseline checkout.
- Add feature tests that fail on unmodified baseline for the intended missing behavior.
- Add/select regression tests that should pass before and after the patch.
- Follow the repository's native test conventions.
- Cover edge cases, invalid inputs, compatibility, and error behavior.
- Avoid tests that fail for unrelated reasons such as import errors, syntax errors, missing dependencies, or broken fixtures.

Classify tests explicitly:
- **fail-to-pass:** fail on baseline for the intended reason and pass with the reference patch.
- **pass-to-pass:** regression tests that pass both before and after.

Run the upstream baseline suite first. Document pre-existing upstream failures separately; never attribute them to the task or hide them.

## 8. Harbor v0.25.x packaging

Inspect the actual installed Harbor version and official schema/examples before writing packaging code. Capture version and CLI help in the report.

Generate one Harbor-compatible task directory per accepted feature. Use exact task filenames, TOML fields, Dockerfile conventions, test harness layout, and reward/agent conventions required by the installed version.

A conceptual task may include instructions, metadata, isolated container environment, tests, reference solution/patch, and fail-to-pass/pass-to-pass classifications. This is not a literal schema: verify the actual one first.

Requirements:
- Each task builds in a clean environment.
- Pin dependencies where practical.
- Keep oracle/reference patch hidden from agent-visible files if required by benchmark design.
- Make tests deterministic and offline where possible.
- Never bake secrets into images.
- Validate metadata with Harbor's actual parser/CLI.
- Record task ID → source SHA, patch, tests, package path in a manifest.

## 9. Required validation

Implement an orchestrated validation command. Discover the correct CLI flags using the installed release's `harbor run --help` or equivalent.

### Baseline/no-op
Run each task on unmodified baseline with Harbor's supported no-op agent. Verify environment startup and task execution. New feature tests should fail for the intended missing-feature reason; regression tests should pass where exposed. Interpret reward using Harbor's actual contract (a binary task may use 0.0 for unsolved, but verify). Null reward, build failure, timeout, malformed result, or execution error is a failure—not success.

### Oracle
Run each task with Harbor's supported oracle/reference agent. Verify the reference patch is applied in the intended environment, feature tests pass, regression tests pass, and Harbor reports successful reward according to its actual contract (often 1.0 for binary reward; verify). Require clean completion.

### Mutation / behavior sensitivity
For each task introduce at least one meaningful behavior-changing mutation around the new feature's key behavior, run relevant tests, and record that the mutation is detected. Do not count syntax/import failure as meaningful mutation coverage.

### Repeatability
Re-run key checks from a clean checkout. Compare artifacts for deterministic output where practical. Ensure tasks do not share mutable state. Validate every package before declaring success. Produce machine-readable JSON and human-readable Markdown evidence reports.

Earlier planning considered these commands:

```bash
harbor run -p <task-path> -a nop -k 1 -o <output-path> --no-delete -y
harbor run -p <task-path> -a oracle -k 1 -o <output-path> --no-delete -y
```

These are examples only. Confirm exact flags, agent identifiers, output arguments, and task path syntax against the installed Harbor v0.25.x CLI. Execute the actual supported commands and record them.

## 10. LLM provider

Use a provider abstraction, not a hard dependency on one vendor.
- Read credentials only from environment variables.
- Include .env.example with dummy placeholders only.
- Never log secrets.
- Provide deterministic offline/mock mode for tests and development.
- Clearly label mock output; never claim it is live model generation.
- Validate structured model output and retry safely on malformed responses.
- Treat model output as untrusted. Validate paths, patches, metadata, and commands.
- Do not execute arbitrary generated shell commands without allowlisting and isolation.

Without an API key, repository analysis and deterministic fixtures must still work, while live generation is reported unavailable.

## 11. CLI

Implement a polished CLI with help and clear exit codes. Suggested commands:
- `clicksmith doctor`: check Python, Git, Docker, Harbor, provider config.
- `clicksmith inspect`: clone/verify source and build inventory.
- `clicksmith generate`: propose, score, deduplicate, and specify tasks.
- `clicksmith package`: create Harbor packages.
- `clicksmith validate`: run baseline, oracle, mutation, and quality gates.
- `clicksmith report`: render evidence reports.
- `clicksmith run-all`: orchestrate resumable workflow.

Typer or Click may be used for the CLI; avoid confusing your package naming with the upstream Click source. Support explicit work/output paths and configuration. Make long steps resumable and avoid overwriting prior evidence without confirmation or a new run ID.

## 12. Evidence reports and demo

Reports must include project/pipeline version, source URL and full baseline SHA, Harbor/Python/Git/Docker versions, provider mode (never secrets), candidate decisions, accepted task IDs/paths, patch hashes, test counts/results, no-op and oracle run IDs/rewards/status/log paths, mutation outcomes, failed checks, blockers, and overall pass/fail.

Sample reports are test fixtures only and must be labeled as sample data. Do not mix them with real evidence. Screenshots/recordings must come from actual runs.

Add a demo walkthrough: doctor → inspect → generate → package → validate → report.

## 13. Security and reliability

- Never commit .env, API tokens, private keys, or credentials.
- Add a suitable .gitignore.
- Validate generated paths remain inside the configured workspace.
- Use subprocess argument arrays, not shell interpolation.
- Add timeouts and capture stdout/stderr.
- Handle Ctrl+C and partial failures safely.
- Use temporary directories for patch application/tests.
- Avoid unsafe archive extraction and untrusted Docker build contexts.
- Keep generated patches and task instructions reviewable.
- Redact secrets from logs and reports.

## 14. ClickSmith tests

Write unit/integration tests for repository allowlisting and commit pinning, dirty checkout rejection, inventory extraction, candidate deduplication/overlap, specification validation, patch application, Harbor schema packaging, CLI invocation/result parsing, reward classification, mutation classification, provenance serialization, secret redaction, and mock provider mode.

Use temporary Git repos and fake subprocess/Harbor adapters for unit tests. Mark Docker/Harbor integration tests separately. Missing external dependencies must not masquerade as passing integration tests.

Run formatter, linter, type checks if configured, and the full local suite. Fix failures instead of suppressing them.

## 15. Documentation

Update README with actual architecture, prerequisites, setup, configuration, exact CLI commands, stage-by-stage usage, Harbor version, output layout, validation approach, and known limitations. Add .env.example, .gitignore, config example, illustrative task spec, demo guide, and troubleshooting.

Remove placeholders from README once implementation is complete. Every documented command must be real and tested.

## 16. Execution phases

1. Inspect workspace and challenge constraints; do not overwrite user work blindly.
2. Scaffold package, CLI, configuration, models, logging, and tests.
3. Implement Git baseline manager and provenance.
4. Implement Click source/API/test inventory.
5. Implement candidate generation and novelty checks.
6. Implement specifications, reference patches, and tests.
7. Inspect Harbor v0.25.x and implement exact packaging.
8. Implement no-op and oracle runners.
9. Implement mutation checks and quality gates.
10. Implement reports and demo workflow.
11. Run all available tests/integrations; distinguish verified, skipped, and blocked.
12. Update README and produce an evidence summary.

Do not stop at scaffolding. Continue until complete or a real external blocker prevents progress. Do not ask for approval at each phase.

## 17. Definition of done

- [ ] Approved source and actual full baseline SHA recorded.
- [ ] Repository inventory generated from real source.
- [ ] Candidate novelty checked against APIs/tests/docs.
- [ ] Accepted tasks are distinct feature-development tasks.
- [ ] Each task has specification, reference patch, and tests.
- [ ] Feature tests fail on baseline for intended reason.
- [ ] Reference patch passes feature and regression tests.
- [ ] Harbor packages validate against real v0.25.x schema.
- [ ] Baseline/no-op Harbor runs complete and are correctly classified.
- [ ] Oracle Harbor runs complete and are correctly classified.
- [ ] Mutation checks detect meaningful behavior changes.
- [ ] Reports contain real provenance and execution evidence.
- [ ] Project tests pass; external blockers are explicit.
- [ ] README matches implementation.
- [ ] A real end-to-end demo can be recorded.

At completion print: changed files; exact commands; source URL and full SHA; actual task count/names; Harbor version; real no-op/oracle results; mutation results; tests and outcomes; blockers; and exact demo sequence.

**Start by inspecting the current workspace and official Harbor v0.25.x installation/docs. Then implement. Make sensible engineering decisions, but never fabricate evidence.**


## 18. Mandatory final submission PDF

**You must generate the final solution-deck PDF as part of this project. Do not leave the deliverable as Markdown only.** The hackathon submission form requires a solution deck PDF with a maximum file size of **5 MB**.

After the implementation and validation work is complete:

1. Create a polished, professional solution deck of approximately 10–12 slides, suitable for hackathon judges. Use a consistent visual theme, readable typography, concise explanations, architecture/workflow diagrams, and real screenshots or terminal captures where available.
2. Cover: title/team, problem, proposed solution, end-to-end workflow, architecture, source repository and pinned baseline, task-generation approach and actual generated tasks, Harbor packaging, validation methodology, actual no-op/oracle and mutation results, demo flow, limitations, and conclusion.
3. Use the actual project implementation and evidence reports as the source of truth. Do not reuse placeholder claims from the draft deck. Do not invent metrics, task counts, baseline SHAs, Harbor rewards, test results, model usage, or screenshots.
4. Clearly distinguish completed and verified work from skipped checks, limitations, and external blockers. If a result is unavailable, label it as not run/unverified rather than filling in an expected value.
5. Generate the PDF from a reproducible source format (for example, Markdown/HTML or a presentation source) and keep that source in the repository, such as `docs/solution_deck/`.
6. Save the final PDF at **`submission/ClickSmith_Solution_Deck.pdf`** (or another clearly documented path), ensure it opens correctly, has selectable/readable text where appropriate, and is **under 5 MB**.
7. Add a validation step/script that checks the PDF exists, is non-empty, can be opened/read by a PDF parser, and is below the 5 MB limit. Report the exact file size.
8. Add the PDF and its editable source files to the repository, unless the repository's size policy or an explicit challenge rule prohibits committing the binary. If it cannot be committed, retain it as a build artifact and clearly state where it was generated.
9. Update README with the exact PDF path and reproducible build command. Include the final deck in the completion report and provide a direct GitHub file link when available.

Do not generate the final PDF prematurely with fabricated results. Build it after validation so the deck reflects the real state of the solution. If a PDF tool or dependency is unavailable, install/use an appropriate permitted PDF-generation library or report the precise blocker; do not silently omit the PDF deliverable.

Add this item to the Definition of Done:
- [ ] Final evidence-based solution deck PDF generated, opens successfully, is under 5 MB, and is included in the repository or retained as a clearly identified build artifact.
