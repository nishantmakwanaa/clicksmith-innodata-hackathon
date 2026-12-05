# ClickSmith — Verified Coding Task Factory

**Innodata AI Hackathon · Coding Task Factory challenge**

ClickSmith is a validation-first pipeline for generating feature-development coding tasks from a pinned open-source repository and packaging those tasks for **Harbor v0.25.x**.

> **Status:** This repository currently contains the project specification and implementation prompt. The generator, task packages, and validation results are not claimed to exist until implemented and run.

## Problem

Coding-agent benchmarks need more than natural-language feature requests. Every task should be grounded in a real codebase, precisely specified, accompanied by a reference implementation, distinguish an unsolved baseline from a correct solution, preserve existing behavior, and run reproducibly in isolation.

## Proposed workflow

1. Pin an approved upstream repository to a verified full commit SHA.
2. Analyze source modules, public APIs, tests, documentation, and relevant history.
3. Propose candidate feature tasks and reject duplicates or untestable ideas.
4. Produce precise specifications and acceptance criteria.
5. Generate a reference patch, feature tests, and regression tests.
6. Package each task using the exact Harbor v0.25.x schema.
7. Validate baseline/no-op and oracle executions.
8. Run mutation/behavior-sensitivity checks.
9. Export provenance-rich JSON and Markdown reports.

## Challenge source repositories

The challenge instructions specify one of these repositories:

- [pallets/click](https://github.com/pallets/click)
- [colinhacks/zod](https://github.com/colinhacks/zod)
- [open-source-parsers/jsoncpp](https://github.com/open-source-parsers/jsoncpp)

The initial implementation target is **pallets/click**. Verify the selected source and baseline against the official challenge guide. Never invent or hardcode a commit SHA.

The pipeline must use **Harbor v0.25.x**. Inspect the installed version, CLI help, official docs, and working examples before creating task metadata or layouts. Do not guess the Harbor schema.

## Candidate feature directions

These are hypotheses only; inspect Click's baseline code, APIs, tests, docs, and history before accepting any. Reject overlap with existing behavior and replace invalid ideas with genuinely novel feature work.

- Configuration profiles with explicit resolution semantics
- Declarative option dependency and conflict rules
- Structured command lifecycle events
- Layered configuration-file loading with deterministic merge semantics
- Context-aware command suggestions with configurable ranking

Click already has environment-variable, default-map, context, option, and completion features. Novelty must be demonstrated, not assumed. Produce fewer than five tasks if five valid tasks cannot be justified.

## Intended technology

- Python for orchestration and analysis
- Git for source pinning and patch management
- Harbor v0.25.x for task execution and packaging
- Docker/container environments
- pytest or the repository's native test framework
- Configurable LLM provider, with secrets supplied only through environment variables

Provide deterministic offline/mock mode for development, but label it clearly. Never claim mock output is genuine LLM generation.

## Validation principles

A task is accepted only when evidence shows:

- The checkout is clean and matches the recorded full baseline SHA.
- The upstream baseline test suite passes (or pre-existing failures are documented).
- New feature tests fail on baseline for the intended reason.
- The reference patch applies cleanly and makes feature tests pass.
- Regression tests continue to pass with the reference patch.
- Harbor no-op/baseline execution completes and signals the task is unsolved according to Harbor's actual reward semantics.
- Harbor oracle execution completes and passes.
- Null rewards, build failures, timeouts, malformed results, and execution errors are failures, not successes.
- Behavior-changing mutations are detected.
- Re-runs are traceable and reproducible.

Use actual Harbor CLI syntax discovered from the installed release. Never fabricate hashes, test output, rewards, run IDs, or screenshots.

## Target repository layout

The implementation may refine this structure while preserving clear module boundaries:

```text
clicksmith-innodata-hackathon/
├── README.md
├── ANTIGRAVITY_MASTER_PROMPT.md
├── pyproject.toml
├── src/clicksmith/
│   ├── cli.py
│   ├── config.py
│   ├── git_ops.py
│   ├── repository_analysis/
│   ├── task_generation/
│   ├── harbor/
│   ├── validation/
│   └── reporting/
├── templates/
├── tests/
├── examples/
├── generated_tasks/
└── reports/
```

## Getting started

The implementation is not present yet. After Antigravity builds it, follow the exact setup and CLI commands documented by the project. Update this section so every command shown has actually been run and verified.

## Submission evidence checklist

- [ ] Approved upstream repository and full baseline SHA
- [ ] Harbor v0.25.x version
- [ ] Final task names and package paths
- [ ] Baseline/no-op Harbor logs, statuses, and rewards
- [ ] Oracle Harbor logs, statuses, and rewards
- [ ] Feature and regression test results
- [ ] Mutation-test evidence
- [ ] Reproducibility report
- [ ] Real end-to-end demo video
- [ ] Final solution deck PDF (submission form limit: 5 MB)

## References

- [Click](https://github.com/pallets/click)
- [Zod](https://github.com/colinhacks/zod)
- [JsonCpp](https://github.com/open-source-parsers/jsoncpp)
- [Harbor documentation](https://harborframework.com/)
- [Antigravity master implementation prompt](./ANTIGRAVITY_MASTER_PROMPT.md)

## Integrity

This repository begins as a project specification. Claim features, task counts, test passes, Harbor rewards, or successful validations only after they have been produced and checked.
