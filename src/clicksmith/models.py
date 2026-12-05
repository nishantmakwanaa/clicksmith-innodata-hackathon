"""Typed domain models for ClickSmith analysis, generation, packaging, and validation."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class ToolVersions(BaseModel):
    """Versions of external tools observed during a run."""

    clicksmith: str
    python: str
    git: str | None = None
    docker: str | None = None
    docker_daemon_running: bool = False
    harbor: str | None = None
    pytest: str | None = None


class ProvenanceRecord(BaseModel):
    """Immutable provenance metadata for a pinned repository checkout."""

    run_id: str
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    repo_url: str
    requested_ref: str
    baseline_sha: str
    checkout_path: str
    is_clean: bool
    provider_mode: str
    tool_versions: ToolVersions


class SymbolInfo(BaseModel):
    """Extracted Python symbol from source AST analysis."""

    name: str
    kind: Literal["class", "function", "method"]
    module: str
    lineno: int
    signature: str
    docstring_summary: str = ""
    is_public: bool = True


class ModuleInfo(BaseModel):
    """Source module summary."""

    path: str
    module_name: str
    line_count: int
    classes: list[str] = Field(default_factory=list)
    functions: list[str] = Field(default_factory=list)
    symbols: list[SymbolInfo] = Field(default_factory=list)


class TestFileInfo(BaseModel):
    """Discovered test file metadata."""

    path: str
    line_count: int
    test_names: list[str] = Field(default_factory=list)
    fixtures: list[str] = Field(default_factory=list)


class CommitSummary(BaseModel):
    """Recent upstream commit summary."""

    sha: str
    subject: str


class RepoInventory(BaseModel):
    """Structured inventory of the pinned repository."""

    repo_url: str
    baseline_sha: str
    package_name: str
    source_files: list[ModuleInfo] = Field(default_factory=list)
    public_exports: list[str] = Field(default_factory=list)
    test_files: list[TestFileInfo] = Field(default_factory=list)
    doc_files: list[str] = Field(default_factory=list)
    recent_commits: list[CommitSummary] = Field(default_factory=list)
    total_source_lines: int = 0
    total_test_cases: int = 0


class CandidateDecision(StrEnum):
    """Accept or reject decision from the novelty & quality gate."""

    ACCEPT = "accept"
    REJECT = "reject"


class OverlapMatch(BaseModel):
    """Concrete codebase match found during novelty checking."""

    location: str
    symbol_or_term: str
    reason: str
    severity: Literal["low", "medium", "high"]


class FeatureCandidate(BaseModel):
    """Evaluated feature-development task candidate."""

    task_id: str
    title: str
    user_problem: str
    inspected_artifacts: list[str] = Field(default_factory=list)
    overlap_matches: list[OverlapMatch] = Field(default_factory=list)
    overlap_score: float = Field(ge=0.0, le=1.0)
    novelty_rationale: str
    scope: list[str] = Field(default_factory=list)
    non_goals: list[str] = Field(default_factory=list)
    complexity: Literal["low", "medium", "high"] = "medium"
    risk: Literal["low", "medium", "high"] = "low"
    acceptance_criteria: list[str] = Field(default_factory=list)
    testability_notes: str
    decision: CandidateDecision
    decision_reason: str
    generation_source: Literal["offline-deterministic", "llm"] = "offline-deterministic"


class TaskSpec(BaseModel):
    """Agent-facing feature specification (never exposes the reference patch)."""

    task_id: str
    title: str
    problem_context: str
    expected_behavior: list[str]
    api_cli_contract: list[str]
    requirements: list[str]
    constraints: list[str]
    edge_cases: list[str]
    compatibility: list[str]
    non_goals: list[str]
    acceptance_criteria: list[str]
    examples: list[str]

    def to_instruction_markdown(self) -> str:
        """Render the Harbor ``instruction.md`` prompt cleanly."""
        sections: list[str] = [
            f"# {self.title}",
            "",
            "## Problem & Context",
            self.problem_context,
            "",
            "## Expected Behavior",
            *[f"- {item}" for item in self.expected_behavior],
            "",
            "## Public API / CLI Contract",
            *[f"- {item}" for item in self.api_cli_contract],
            "",
            "## Requirements & Constraints",
            *[f"- {item}" for item in self.requirements],
            *[f"- Constraint: {item}" for item in self.constraints],
            "",
            "## Edge Cases & Compatibility",
            *[f"- {item}" for item in self.edge_cases],
            *[f"- Compatibility: {item}" for item in self.compatibility],
            "",
            "## Non-Goals",
            *[f"- {item}" for item in self.non_goals],
            "",
            "## Measurable Acceptance Criteria",
            *[f"- {item}" for item in self.acceptance_criteria],
            "",
            "## Examples",
            *self.examples,
            "",
        ]
        return "\n".join(sections)


class TestClassification(BaseModel):
    """Explicit fail-to-pass and pass-to-pass test mapping."""

    __test__ = False

    fail_to_pass_file: str
    fail_to_pass_tests: list[str]
    pass_to_pass_files: list[str]


class GeneratedTaskArtifact(BaseModel):
    """Complete generated feature task prior to/alongside Harbor packaging."""

    task_id: str
    spec: TaskSpec
    reference_patch: str
    patch_sha256: str
    feature_test_relpath: str
    feature_test_content: str
    tests: TestClassification
    mutation_target_file: str
    mutation_description: str
    mutation_find: str
    mutation_replace: str


class HarborPackageManifest(BaseModel):
    """Record linking a Harbor task package back to its pinned baseline and patch."""

    task_id: str
    package_dir: str
    baseline_sha: str
    patch_sha256: str
    harbor_lint_passed: bool = False
    harbor_lint_findings: list[str] = Field(default_factory=list)
    schema_valid: bool = False


class PytestRunResult(BaseModel):
    """Structured outcome of a pytest run."""

    phase: str
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    xfailed: int = 0
    deselected: int = 0
    returncode: int
    failure_reasons: list[str] = Field(default_factory=list)
    summary_line: str = ""
    raw_output_tail: str = ""


class HarborTrialEvidence(BaseModel):
    """Recorded evidence from running Harbor CLI (`nop` or `oracle`)."""

    task_id: str
    agent: Literal["nop", "oracle"]
    command: list[str]
    status: Literal["completed", "blocked", "failed"]
    reward: float | None = None
    trial_id: str | None = None
    output_dir: str | None = None
    log_path: str | None = None
    blocker_or_error: str | None = None


class MutationResult(BaseModel):
    """Outcome of introducing a behavior-changing mutation and re-running feature tests."""

    task_id: str
    target_file: str
    description: str
    detected: bool
    returncode: int
    failed_tests: int = 0
    passed_tests: int = 0
    summary_line: str = ""


class TaskValidationResult(BaseModel):
    """Full validation record for one generated task."""

    task_id: str
    patch_applies_cleanly: bool = False
    baseline_feature_tests: PytestRunResult | None = None
    baseline_intended_failure: bool = False
    oracle_feature_tests: PytestRunResult | None = None
    oracle_regression_tests: PytestRunResult | None = None
    harbor_lint_passed: bool = False
    harbor_lint_findings: list[str] = Field(default_factory=list)
    harbor_nop: HarborTrialEvidence | None = None
    harbor_oracle: HarborTrialEvidence | None = None
    mutation: MutationResult | None = None
    repeatability_verified: bool = False
    quality_gate_passed: bool = False
    gate_failures: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)


class EvidenceReport(BaseModel):
    """Top-level provenance and validation evidence report."""

    provenance: ProvenanceRecord
    inventory_summary: dict[str, object]
    upstream_baseline_suite: PytestRunResult | None = None
    candidates: list[FeatureCandidate] = Field(default_factory=list)
    packages: list[HarborPackageManifest] = Field(default_factory=list)
    validations: list[TaskValidationResult] = Field(default_factory=list)
    overall_local_gates_passed: bool = False
    overall_harbor_container_trials_passed: bool = False
    blockers: list[str] = Field(default_factory=list)
