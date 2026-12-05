"""Orchestrated task quality-gate validation."""

from __future__ import annotations

from pathlib import Path

from clicksmith.harbor.runner import run_harbor_trial
from clicksmith.harbor.schema import lint_harbor_task, validate_harbor_task_dir
from clicksmith.models import (
    GeneratedTaskArtifact,
    HarborPackageManifest,
    TaskValidationResult,
)
from clicksmith.validation.baseline import run_task_baseline_tests
from clicksmith.validation.mutation import run_mutation_check
from clicksmith.validation.oracle import run_oracle_validation


def validate_task_package(
    *,
    source_repo: Path,
    baseline_sha: str,
    artifact: GeneratedTaskArtifact,
    manifest: HarborPackageManifest,
    jobs_dir: Path,
    run_harbor_trials: bool = True,
    command_timeout_sec: float = 180.0,
    harbor_timeout_sec: float = 600.0,
) -> TaskValidationResult:
    """Execute all local and Harbor validation gates for one packaged task."""
    task_dir = Path(manifest.package_dir)
    gate_failures: list[str] = []
    blockers: list[str] = []

    # 1. Baseline feature tests (must fail for intended missing-feature reason)
    base_res, intended_fail = run_task_baseline_tests(
        source_repo, baseline_sha, artifact, timeout_sec=command_timeout_sec
    )
    if not intended_fail:
        gate_failures.append(
            f"Baseline feature tests did not fail for intended reason (rc={base_res.returncode}, failed={base_res.failed})."
        )

    # 2. Oracle clean patch + feature tests + regression tests
    clean_apply, oracle_feat, oracle_reg = run_oracle_validation(
        source_repo, baseline_sha, artifact, timeout_sec=command_timeout_sec
    )
    if not clean_apply:
        gate_failures.append("Reference patch failed to apply cleanly to fresh baseline.")
    if oracle_feat is None or oracle_feat.returncode != 0 or oracle_feat.failed > 0:
        gate_failures.append("Oracle feature tests failed after applying reference patch.")
    if oracle_reg is None or oracle_reg.returncode != 0 or oracle_reg.failed > 0:
        gate_failures.append("Oracle regression tests failed after applying reference patch.")

    # 3. Repeatability check: re-run oracle patch check in a second fresh isolated copy
    repeat_ok, repeat_feat, _ = run_oracle_validation(
        source_repo, baseline_sha, artifact, timeout_sec=command_timeout_sec
    )
    repeatability_verified = bool(
        repeat_ok
        and repeat_feat is not None
        and oracle_feat is not None
        and repeat_feat.passed == oracle_feat.passed
        and repeat_feat.failed == 0
    )
    if not repeatability_verified:
        gate_failures.append("Repeatability re-run did not match deterministic oracle pass count.")

    # 4. Mutation test
    mutation = run_mutation_check(
        source_repo, baseline_sha, artifact, timeout_sec=command_timeout_sec
    )
    if not mutation.detected:
        gate_failures.append("Behavior-changing mutation was not detected by feature tests.")

    # 5. Harbor v0.25.x schema & lint
    schema_ok = validate_harbor_task_dir(task_dir)
    lint_ok, lint_findings = lint_harbor_task(task_dir)
    if not schema_ok:
        gate_failures.append("Harbor Task.is_valid_dir() failed.")
    if not lint_ok:
        gate_failures.append(f"Harbor lint reported {len(lint_findings)} findings.")

    # 6. Harbor container trials (nop and oracle)
    harbor_nop = None
    harbor_oracle = None
    if run_harbor_trials:
        harbor_nop = run_harbor_trial(
            task_id=artifact.task_id,
            task_dir=task_dir,
            agent="nop",
            jobs_dir=jobs_dir,
            timeout_sec=harbor_timeout_sec,
        )
        harbor_oracle = run_harbor_trial(
            task_id=artifact.task_id,
            task_dir=task_dir,
            agent="oracle",
            jobs_dir=jobs_dir,
            timeout_sec=harbor_timeout_sec,
        )
        for trial in (harbor_nop, harbor_oracle):
            if trial.status == "blocked" and trial.blocker_or_error:
                blockers.append(f"Harbor {trial.agent}: {trial.blocker_or_error}")
            elif trial.status == "failed":
                gate_failures.append(
                    f"Harbor {trial.agent} failed: {trial.blocker_or_error}"
                )
        if harbor_nop.status == "completed" and harbor_nop.reward != 0.0:
            gate_failures.append(
                f"Harbor nop expected reward 0.0 (unsolved), got {harbor_nop.reward}."
            )
        if harbor_oracle.status == "completed" and harbor_oracle.reward != 1.0:
            gate_failures.append(
                f"Harbor oracle expected reward 1.0 (solved), got {harbor_oracle.reward}."
            )

    return TaskValidationResult(
        task_id=artifact.task_id,
        patch_applies_cleanly=clean_apply,
        baseline_feature_tests=base_res,
        baseline_intended_failure=intended_fail,
        oracle_feature_tests=oracle_feat,
        oracle_regression_tests=oracle_reg,
        harbor_lint_passed=lint_ok,
        harbor_lint_findings=lint_findings,
        harbor_nop=harbor_nop,
        harbor_oracle=harbor_oracle,
        mutation=mutation,
        repeatability_verified=repeatability_verified,
        quality_gate_passed=(len(gate_failures) == 0),
        gate_failures=gate_failures,
        blockers=blockers,
    )
