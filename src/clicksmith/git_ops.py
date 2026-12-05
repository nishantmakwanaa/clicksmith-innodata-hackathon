"""Safe Git operations: allowlist pinning, SHA verification, and isolated worktrees."""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from clicksmith.config import is_valid_full_sha, validate_approved_repo
from clicksmith.errors import DirtyCheckoutError, GitOperationError, PatchApplicationError
from clicksmith.models import CommitSummary
from clicksmith.security import ensure_within_directory, run_subprocess


def _git(args: list[str], cwd: Path | None = None, timeout_sec: float = 180.0) -> str:
    result = run_subprocess(["git", *args], cwd=cwd, timeout_sec=timeout_sec)
    if result.returncode != 0:
        raise GitOperationError(
            f"git {' '.join(args)} failed (exit {result.returncode}): {result.stderr.strip()}"
        )
    return result.stdout.strip()


def verify_remote_origin(repo_dir: Path, expected_url: str) -> str:
    """Verify the checkout's ``origin`` remote matches the approved canonical URL."""
    canonical_expected = validate_approved_repo(expected_url)
    origin_url = _git(["remote", "get-url", "origin"], cwd=repo_dir)
    canonical_actual = validate_approved_repo(origin_url)
    if canonical_actual.lower() != canonical_expected.lower():
        raise GitOperationError(
            f"Remote origin {origin_url!r} does not match expected {canonical_expected!r}."
        )
    return canonical_actual


def verify_clean_checkout(repo_dir: Path) -> None:
    """Reject checkouts with uncommitted modifications or untracked files."""
    status = _git(["status", "--porcelain"], cwd=repo_dir)
    if status:
        raise DirtyCheckoutError(
            f"Repository checkout at {repo_dir} is dirty:\n{status}"
        )


def resolve_full_sha(repo_dir: Path, ref: str = "HEAD") -> str:
    """Resolve ``ref`` to a verified 40-character hexadecimal SHA."""
    sha = _git(["rev-parse", "--verify", f"{ref}^{{commit}}"], cwd=repo_dir)
    if not is_valid_full_sha(sha):
        raise GitOperationError(f"Resolved ref {ref!r} is not a 40-char SHA: {sha!r}")
    return sha.lower()


def ensure_pinned_checkout(
    *,
    repo_url: str,
    work_dir: Path,
    ref: str = "HEAD",
    checkout_name: str = "click",
) -> tuple[Path, str]:
    """Clone or reuse an isolated checkout, verify clean state, and pin to full SHA."""
    canonical_url = validate_approved_repo(repo_url)
    work_dir.mkdir(parents=True, exist_ok=True)
    repo_dir = ensure_within_directory(work_dir, checkout_name)

    if not (repo_dir / ".git").exists():
        if repo_dir.exists():
            shutil.rmtree(repo_dir)
        _git(["clone", "--depth", "50", canonical_url, str(repo_dir)], timeout_sec=300.0)
    else:
        verify_remote_origin(repo_dir, canonical_url)
        verify_clean_checkout(repo_dir)

    if ref != "HEAD":
        _git(["checkout", "--detach", ref], cwd=repo_dir)

    sha = resolve_full_sha(repo_dir, "HEAD")
    verify_clean_checkout(repo_dir)
    return repo_dir, sha


def get_recent_commits(repo_dir: Path, limit: int = 15) -> list[CommitSummary]:
    """Return recent commit SHAs and subjects from the pinned checkout."""
    raw = _git(["log", f"-n{limit}", "--format=%H\t%s"], cwd=repo_dir)
    commits: list[CommitSummary] = []
    for line in raw.splitlines():
        if "\t" in line:
            sha, subject = line.split("\t", 1)
            commits.append(CommitSummary(sha=sha.strip(), subject=subject.strip()))
    return commits


@contextmanager
def isolated_baseline_copy(
    source_repo: Path,
    baseline_sha: str,
    prefix: str = "clicksmith-iso-",
) -> Iterator[Path]:
    """Create a fresh temporary checkout pinned strictly to ``baseline_sha``."""
    if not is_valid_full_sha(baseline_sha):
        raise GitOperationError(f"Invalid baseline SHA: {baseline_sha!r}")
    temp_root = Path(tempfile.mkdtemp(prefix=prefix))
    target = temp_root / "repo"
    try:
        _git(["clone", "--no-hardlinks", str(source_repo), str(target)], timeout_sec=180.0)
        _git(["checkout", "--detach", baseline_sha], cwd=target)
        actual_sha = resolve_full_sha(target, "HEAD")
        if actual_sha != baseline_sha.lower():
            raise GitOperationError(
                f"Isolated copy SHA {actual_sha} != pinned baseline {baseline_sha}"
            )
        verify_clean_checkout(target)
        yield target
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)


def apply_unified_patch(repo_dir: Path, patch_text: str) -> None:
    """Check and apply a unified diff patch cleanly inside ``repo_dir``."""
    patch_file = repo_dir / ".clicksmith_tmp.patch"
    patch_file.write_text(patch_text, encoding="utf-8", newline="\n")
    try:
        check = run_subprocess(
            ["git", "apply", "--check", str(patch_file)],
            cwd=repo_dir,
            timeout_sec=60.0,
        )
        if check.returncode != 0:
            raise PatchApplicationError(
                f"Patch check failed:\n{check.stderr.strip()}"
            )
        apply = run_subprocess(
            ["git", "apply", str(patch_file)],
            cwd=repo_dir,
            timeout_sec=60.0,
        )
        if apply.returncode != 0:
            raise PatchApplicationError(
                f"Patch apply failed:\n{apply.stderr.strip()}"
            )
    finally:
        patch_file.unlink(missing_ok=True)
