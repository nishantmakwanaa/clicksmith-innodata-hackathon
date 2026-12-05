"""Tests for ClickSmith configuration, allowlisting, path safety, and secret redaction."""

from __future__ import annotations

from pathlib import Path

import pytest

from clicksmith.config import ClickSmithConfig, is_valid_full_sha, validate_approved_repo
from clicksmith.errors import PathSafetyError, RepositoryNotAllowedError
from clicksmith.security import ensure_within_directory, redact_secrets


def test_repo_allowlist_accepts_approved_and_rejects_others():
    assert validate_approved_repo("pallets/click") == "https://github.com/pallets/click"
    assert validate_approved_repo("https://github.com/pallets/click.git") == "https://github.com/pallets/click"
    assert validate_approved_repo("git@github.com:colinhacks/zod.git") == "https://github.com/colinhacks/zod"

    with pytest.raises(RepositoryNotAllowedError):
        validate_approved_repo("https://github.com/evil/unapproved")


def test_full_sha_validation():
    assert is_valid_full_sha("08b803cf32ceb2ae6a772c62d5da42757a897d44")
    assert not is_valid_full_sha("08b803c")
    assert not is_valid_full_sha("z" * 40)


def test_path_containment_blocks_traversal(tmp_path: Path):
    safe = ensure_within_directory(tmp_path, "sub/file.txt")
    assert safe == (tmp_path / "sub" / "file.txt").resolve()

    with pytest.raises(PathSafetyError):
        ensure_within_directory(tmp_path, "../escape.txt")


def test_secret_redaction_scrubs_env_and_patterns(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-testsecretkey1234567890abcd")
    raw = "Authorization: Bearer sk-testsecretkey1234567890abcd and api_key=my_secret_value_99"
    scrubbed = redact_secrets(raw)
    assert "sk-testsecretkey1234567890abcd" not in scrubbed
    assert "my_secret_value_99" not in scrubbed
    assert "[REDACTED" in scrubbed


def test_config_from_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("CLICKSMITH_WORK_DIR", str(tmp_path / "w"))
    monkeypatch.setenv("CLICKSMITH_PROVIDER_MODE", "offline")
    cfg = ClickSmithConfig.from_yaml_and_env()
    assert cfg.work_dir == tmp_path / "w"
    assert cfg.provider_mode == "offline"
