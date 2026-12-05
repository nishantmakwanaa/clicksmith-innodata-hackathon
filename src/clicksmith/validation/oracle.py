"""Oracle validation: clean patch apply, feature tests, and regression tests."""

from __future__ import annotations

from pathlib import Path

from clicksmith.errors import PatchApplicationError
from clicksmith.git_ops import apply_unified_patch, isolated_baseline_copy
from clicksmith.models import GeneratedTaskArtifact, PytestRunResult
from clicksmith.validation.baseline import run_pytest_in_repo


def run_oracle_validation(
    source_repo: Path,
    baseline_sha: str,
    artifact: GeneratedTaskArtifact,
    *,
    timeout_sec: float = 180.0,
) -> tuple[bool, PytestRunResult | None, PytestRunResult | None]:
    """Apply reference patch in a fresh baseline checkout and run feature + regression tests."""
    with isolated_baseline_copy(source_repo, baseline_sha, prefix="clicksmith-oracle-") as iso:
        try:
            apply_unified_patch(iso, artifact.reference_patch)
        except PatchApplicationError:
            return False, None, None

        test_path = iso / artifact.feature_test_relpath
        test_path.parent.mkdir(parents=True, exist_ok=True)
        test_path.write_text(artifact.feature_test_content, encoding="utf-8", newline="\n")

        feature_res = run_pytest_in_repo(
            iso,
            [artifact.feature_test_relpath],
            phase="oracle_feature_tests",
            timeout_sec=timeout_sec,
        )
        regression_res = run_pytest_in_repo(
            iso,
            artifact.tests.pass_to_pass_files,
            phase="oracle_regression_tests",
            timeout_sec=timeout_sec,
        )
        return True, feature_res, regression_res
