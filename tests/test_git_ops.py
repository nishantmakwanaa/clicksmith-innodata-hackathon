"""Tests for Git pinning, dirty checkout rejection, and unified patch application."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from clicksmith.errors import DirtyCheckoutError, PatchApplicationError
from clicksmith.git_ops import (
    apply_unified_patch,
    resolve_full_sha,
    verify_clean_checkout,
)


def _init_temp_repo(repo_dir: Path) -> str:
    repo_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo_dir, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo_dir, check=True)
    (repo_dir / "hello.py").write_text("def greet():\n    return 'hi'\n", encoding="utf-8")
    subprocess.run(["git", "add", "hello.py"], cwd=repo_dir, check=True)
    subprocess.run(["git", "commit", "-m", "initial"], cwd=repo_dir, check=True, capture_output=True)
    return resolve_full_sha(repo_dir, "HEAD")


def test_dirty_checkout_rejected(tmp_path: Path):
    repo = tmp_path / "repo"
    sha = _init_temp_repo(repo)
    assert len(sha) == 40
    verify_clean_checkout(repo)

    (repo / "hello.py").write_text("dirty\n", encoding="utf-8")
    with pytest.raises(DirtyCheckoutError):
        verify_clean_checkout(repo)


def test_apply_unified_patch_and_reject_invalid(tmp_path: Path):
    repo = tmp_path / "repo"
    _init_temp_repo(repo)

    valid_patch = (
        "diff --git a/hello.py b/hello.py\n"
        "--- a/hello.py\n"
        "+++ b/hello.py\n"
        "@@ -1,2 +1,2 @@\n"
        " def greet():\n"
        "-    return 'hi'\n"
        "+    return 'hello world'\n"
    )
    apply_unified_patch(repo, valid_patch)
    assert "hello world" in (repo / "hello.py").read_text(encoding="utf-8")

    with pytest.raises(PatchApplicationError):
        apply_unified_patch(repo, valid_patch)
