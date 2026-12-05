"""Tests for Harbor packaging, CLI, pytest parsing, mutation classification, and reporting."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from clicksmith.cli import app
from clicksmith.harbor.packaging import package_harbor_task
from clicksmith.harbor.runner import _find_reward_and_trial_id
from clicksmith.harbor.schema import lint_harbor_task, validate_harbor_task_dir
from clicksmith.models import (
    CandidateDecision,
    FeatureCandidate,
    GeneratedTaskArtifact,
    ProvenanceRecord,
    TaskSpec,
    TestClassification,
    ToolVersions,
)
from clicksmith.reporting.evidence import build_evidence_report
from clicksmith.reporting.render import render_markdown_report
from clicksmith.repository_analysis.api_inventory import RepoInventory
from clicksmith.validation.baseline import is_intended_feature_failure, parse_pytest_output


def test_harbor_packaging_validates_against_harbor_0_25(tmp_path: Path):
    cand = FeatureCandidate(
        task_id="sample-feature",
        title="Sample Feature",
        user_problem="Problem",
        overlap_score=0.0,
        novelty_rationale="Novel",
        acceptance_criteria=["Works"],
        testability_notes="Testable",
        decision=CandidateDecision.ACCEPT,
        decision_reason="Accepted",
    )
    spec = TaskSpec(
        task_id="sample-feature",
        title="Sample Feature",
        problem_context="Context",
        expected_behavior=["Behavior"],
        api_cli_contract=["API"],
        requirements=["Req"],
        constraints=["Constraint"],
        edge_cases=["Edge"],
        compatibility=["Compat"],
        non_goals=["Non-goal"],
        acceptance_criteria=["Pass"],
        examples=["```python\npass\n```"],
    )
    artifact = GeneratedTaskArtifact(
        task_id="sample-feature",
        spec=spec,
        reference_patch="diff --git a/x b/x\n",
        patch_sha256="a" * 64,
        feature_test_relpath="tests/test_sample.py",
        feature_test_content="def test_x():\n    assert True\n",
        tests=TestClassification(
            fail_to_pass_file="tests/test_sample.py",
            fail_to_pass_tests=["test_x"],
            pass_to_pass_files=["tests/test_basic.py"],
        ),
        mutation_target_file="src/click/core.py",
        mutation_description="Mutate",
        mutation_find="a",
        mutation_replace="b",
    )
    manifest = package_harbor_task(
        output_dir=tmp_path,
        candidate=cand,
        artifact=artifact,
        repo_url="https://github.com/pallets/click",
        baseline_sha="08b803cf32ceb2ae6a772c62d5da42757a897d44",
    )
    task_dir = Path(manifest.package_dir)
    assert manifest.schema_valid is True
    assert manifest.harbor_lint_passed is True, manifest.harbor_lint_findings
    assert validate_harbor_task_dir(task_dir) is True
    lint_ok, findings = lint_harbor_task(task_dir)
    assert lint_ok is True, findings


def test_pytest_parser_and_intended_failure_classification():
    ok_res = parse_pytest_output(
        "oracle",
        "10 passed, 2 skipped in 0.45s\n",
        "",
        0,
    )
    assert ok_res.passed == 10
    assert ok_res.skipped == 2
    assert ok_res.failed == 0

    real_fail = parse_pytest_output(
        "baseline",
        "FAILED tests/test_x.py::test_a - AssertionError: 0 != 2\n1 failed, 1 passed in 0.1s\n",
        "",
        1,
    )
    assert is_intended_feature_failure(real_fail) is True

    broken_syntax = parse_pytest_output(
        "baseline",
        "SyntaxError: invalid syntax\n1 error in 0.1s\n",
        "",
        2,
    )
    assert is_intended_feature_failure(broken_syntax) is False


def test_harbor_reward_extraction(tmp_path: Path):
    trial_dir = tmp_path / "job1" / "trial-1" / "verifier"
    trial_dir.mkdir(parents=True)
    (trial_dir / "reward.txt").write_text("1\n", encoding="utf-8")
    (trial_dir.parent / "result.json").write_text(
        '{"trial_name": "sample__abc123"}', encoding="utf-8"
    )
    reward, trial_id, log_path = _find_reward_and_trial_id(tmp_path / "job1")
    assert reward == 1.0
    assert trial_id == "sample__abc123"
    assert log_path == str(trial_dir)


def test_provenance_report_serialization_and_doctor_cli():
    prov = ProvenanceRecord(
        run_id="run-1",
        repo_url="https://github.com/pallets/click",
        requested_ref="HEAD",
        baseline_sha="08b803cf32ceb2ae6a772c62d5da42757a897d44",
        checkout_path="/tmp/click",
        is_clean=True,
        provider_mode="offline-deterministic",
        tool_versions=ToolVersions(clicksmith="0.1.0", python="3.12.10"),
    )
    inv = RepoInventory(
        repo_url="https://github.com/pallets/click",
        baseline_sha="08b803cf32ceb2ae6a772c62d5da42757a897d44",
        package_name="click",
    )
    report = build_evidence_report(
        provenance=prov,
        inventory=inv,
        upstream_baseline_suite=None,
        candidates=[],
        packages=[],
        validations=[],
    )
    md = render_markdown_report(report)
    assert "08b803cf32ceb2ae6a772c62d5da42757a897d44" in md
    assert "offline-deterministic" in md

    runner = CliRunner()
    res = runner.invoke(app, ["doctor"])
    assert res.exit_code == 0
    assert "ClickSmith Environment Doctor" in res.output
