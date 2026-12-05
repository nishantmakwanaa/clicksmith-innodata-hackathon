# ClickSmith — Solution Deck Draft

> Draft content only. This is not a final evidence-backed PDF. Replace bracketed fields using actual implementation and validation results before exporting.

## 1. Title
**ClickSmith — Verified Coding Task Factory**  
Innodata AI Hackathon · Coding Task Factory  
Author: Nishant Makwana  
Repository: https://github.com/nishantmakwanaa/clicksmith-innodata-hackathon

## 2. Problem
Coding-agent benchmarks need realistic engineering tasks, but manually writing them is slow and inconsistent. A task is not trustworthy merely because an LLM can describe a feature: it must be grounded in a real repository, precisely specified, solvable, regression-safe, and reproducible in an isolated environment.

## 3. Solution
ClickSmith is a validation-first pipeline that analyzes a pinned open-source codebase, proposes novel feature work, generates a specification and reference implementation, creates feature and regression tests, packages the task for Harbor v0.25.x, and validates baseline versus oracle execution.

## 4. Workflow
Repository pinning → codebase inventory → candidate generation → novelty review → task specification → reference patch and tests → Harbor packaging → no-op/baseline validation → oracle validation → mutation checks → evidence report.

## 5. Principles
- Repository-grounded task generation
- Novelty checked against real APIs, tests, and docs
- Feature-development tasks, not bug-fix prompts
- Test-first acceptance criteria
- Baseline and oracle execution required
- Provenance and reproducibility
- No fabricated test or benchmark results

## 6. Technology
[Fill in implemented technologies and exact versions: Python, Git, Docker, Harbor v0.25.x, test framework, and LLM provider/model only if genuinely used.]

## 7. Source and task set
Selected repository: [actual URL]  
Baseline commit: [full 40-character SHA]  
Generated task count: [actual count]  
Task names: [actual names]  
Novelty review: [evidence-backed summary]

## 8. Harbor validation
Harbor version: [actual version]  
No-op/baseline runs: [actual IDs, statuses, rewards]  
Oracle runs: [actual IDs, statuses, rewards]  
Feature tests: [actual counts/results]  
Regression tests: [actual counts/results]  
Mutation checks: [detected / total]

Only enter values supported by actual Harbor logs. Do not fill in expected scores.

## 9. Architecture
[Insert a real diagram or screenshot from the implementation. Explain Git operations, repository analysis, task generation, Harbor packaging, validation, and reporting.]

## 10. Demo
Show a real run: doctor → inspect/pin source → generate/review candidates → package tasks → run Harbor no-op and oracle → open evidence report.

## 11. Results and limitations
Verified outcomes: [actual evidence]  
Known limitations: [honest list]  
Skipped checks or blockers: [honest list]

## 12. Closing
ClickSmith turns task generation into an auditable engineering pipeline: every task is tied to a real codebase revision and accepted only when executable evidence supports it.
