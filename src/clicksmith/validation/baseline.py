"""Baseline and upstream test execution plus pytest output parsing."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from clicksmith.git_ops import isolated_baseline_copy
from clicksmith.models import GeneratedTaskArtifact, PytestRunResult
from clicksmith.security import run_subprocess

_COUNT_RE = re.compile(r"(\d+)\s+(passed|failed|skipped|xfailed|xpassed|deselected|errors?)")
_BROKEN_TEST_INDICATORS = (
    "SyntaxError:",
    "IndentationError:",
    "ModuleNotFoundError:",
    "fixture '",
    "ERROR collecting",
)


def parse_pytest_output(phase: str, stdout: str, stderr: str, returncode: int) -> PytestRunResult:
    """Parse pytest summary counts and failure reasons from captured output."""
    combined = (stdout + "\n" + stderr).strip()
    lines = combined.splitlines()
    summary_line = ""
    for line in reversed(lines):
        if "passed" in line or "failed" in line or "error" in line or "no tests ran" in line:
            summary_line = line.strip()
            break

    counts: dict[str, int] = {
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "xfailed": 0,
        "deselected": 0,
    }
    for num_str, label in _COUNT_RE.findall(summary_line):
        num = int(num_str)
        if label.startswith("error"):
            counts["failed"] += num
        elif label in counts:
            counts[label] += num

    failure_reasons = [
        line.strip()
        for line in lines
        if line.strip().startswith(("FAILED ", "E   ", "ERROR "))
    ][:12]

    return PytestRunResult(
        phase=phase,
        passed=counts["passed"],
        failed=counts["failed"],
        skipped=counts["skipped"],
        xfailed=counts["xfailed"],
        deselected=counts["deselected"],
        returncode=returncode,
        failure_reasons=failure_reasons,
        summary_line=summary_line,
        raw_output_tail="\n".join(lines[-25:]),
    )


def run_pytest_in_repo(
    repo_dir: Path,
    targets: list[str],
    *,
    phase: str,
    timeout_sec: float = 180.0,
) -> PytestRunResult:
    """Execute pytest inside ``repo_dir`` with ``PYTHONPATH=<repo_dir>/src``."""
    cmd = [sys.executable, "-m", "pytest", *targets, "-q", "--tb=short"]
    env = {"PYTHONPATH": str(repo_dir / "src")}
    res = run_subprocess(cmd, cwd=repo_dir, env=env, timeout_sec=timeout_sec)
    return parse_pytest_output(phase, res.stdout, res.stderr, res.returncode)


def run_upstream_baseline_suite(
    source_repo: Path,
    baseline_sha: str,
    *,
    timeout_sec: float = 240.0,
) -> PytestRunResult:
    """Run the unmodified upstream test suite in a fresh isolated baseline checkout."""
    with isolated_baseline_copy(source_repo, baseline_sha, prefix="clicksmith-up-") as iso:
        return run_pytest_in_repo(
            iso,
            ["tests"],
            phase="upstream_baseline",
            timeout_sec=timeout_sec,
        )


def is_intended_feature_failure(result: PytestRunResult) -> bool:
    """Verify baseline test failure stems from missing feature behavior, not broken tests."""
    if result.returncode == 0 or result.failed == 0:
        return False
    text = result.raw_output_tail + "\n" + "\n".join(result.failure_reasons)
    return not any(marker in text for marker in _BROKEN_TEST_INDICATORS)


def run_task_baseline_tests(
    source_repo: Path,
    baseline_sha: str,
    artifact: GeneratedTaskArtifact,
    *,
    timeout_sec: float = 120.0,
) -> tuple[PytestRunResult, bool]:
    """Run task feature tests on unmodified baseline and verify intended failure."""
    with isolated_baseline_copy(source_repo, baseline_sha, prefix="clicksmith-base-") as iso:
        test_path = iso / artifact.feature_test_relpath
        test_path.parent.mkdir(parents=True, exist_ok=True)
        test_path.write_text(artifact.feature_test_content, encoding="utf-8", newline="\n")
        result = run_pytest_in_repo(
            iso,
            [artifact.feature_test_relpath],
            phase="baseline_feature_tests",
            timeout_sec=timeout_sec,
        )
        return result, is_intended_feature_failure(result)
