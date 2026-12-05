"""Additional tests for LLM structured retries, mutation checks, and CLI error handling."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from clicksmith.cli import app
from clicksmith.errors import LLMProviderError
from clicksmith.llm.provider import OpenAICompatibleProvider
from clicksmith.models import (
    CandidateDecision,
    FeatureCandidate,
    GeneratedTaskArtifact,
    TaskSpec,
    TestClassification,
)
from clicksmith.validation.mutation import run_mutation_check


def test_openai_provider_retries_malformed_json_and_validates(monkeypatch: pytest.MonkeyPatch):
    calls = 0

    class FakeResp:
        def __init__(self, payload: dict[str, object]) -> None:
            self._payload = payload

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return self._payload

    def fake_post(*args: object, **kwargs: object) -> FakeResp:
        nonlocal calls
        calls += 1
        if calls == 1:
            return FakeResp({"choices": [{"message": {"content": "{not-json"}}]})
        valid = FeatureCandidate(
            task_id="t1",
            title="Test",
            user_problem="P",
            overlap_score=0.0,
            novelty_rationale="N",
            acceptance_criteria=["A"],
            testability_notes="T",
            decision=CandidateDecision.ACCEPT,
            decision_reason="ok",
        ).model_dump(mode="json")
        return FakeResp({"choices": [{"message": {"content": json.dumps(valid)}}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    provider = OpenAICompatibleProvider(api_key="sk-fake-secret-123456789", model="m")
    result = provider.complete_structured(
        system_prompt="sys",
        user_prompt="usr",
        schema_model=FeatureCandidate,
    )
    assert result.task_id == "t1"
    assert calls == 2


def test_openai_provider_redacts_secret_on_http_error(monkeypatch: pytest.MonkeyPatch):
    secret = "sk-my-very-secret-key-9999999"

    def failing_post(*args: object, **kwargs: object) -> object:
        raise httpx.ConnectError(f"failed with {secret}")

    monkeypatch.setattr(httpx, "post", failing_post)
    provider = OpenAICompatibleProvider(api_key=secret, model="m", max_retries=0)
    with pytest.raises(LLMProviderError) as exc_info:
        provider.complete_structured(
            system_prompt="sys",
            user_prompt="usr",
            schema_model=FeatureCandidate,
        )
    assert secret not in str(exc_info.value)


def test_mutation_check_detects_broken_behavior(tmp_path: Path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)
    (repo / "src" / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@e.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()

    patch = (
        "diff --git a/src/calc.py b/src/calc.py\n"
        "--- a/src/calc.py\n"
        "+++ b/src/calc.py\n"
        "@@ -1,2 +1,4 @@\n"
        " def add(a, b):\n"
        "     return a + b\n"
        "+def mul(a, b):\n"
        "+    return a * b\n"
    )
    artifact = GeneratedTaskArtifact(
        task_id="mul-feature",
        spec=TaskSpec(
            task_id="mul-feature",
            title="Mul",
            problem_context="C",
            expected_behavior=["B"],
            api_cli_contract=["A"],
            requirements=["R"],
            constraints=["K"],
            edge_cases=["E"],
            compatibility=["C"],
            non_goals=["N"],
            acceptance_criteria=["P"],
            examples=["ex"],
        ),
        reference_patch=patch,
        patch_sha256="b" * 64,
        feature_test_relpath="tests/test_mul.py",
        feature_test_content="from calc import mul\n\ndef test_mul():\n    assert mul(3, 4) == 12\n",
        tests=TestClassification(
            fail_to_pass_file="tests/test_mul.py",
            fail_to_pass_tests=["test_mul"],
            pass_to_pass_files=[],
        ),
        mutation_target_file="src/calc.py",
        mutation_description="Return addition instead of multiplication",
        mutation_find="    return a * b",
        mutation_replace="    return a + b",
    )
    mut = run_mutation_check(repo, sha, artifact)
    assert mut.detected is True
    assert mut.failed_tests == 1


def test_cli_inspect_rejects_unapproved_repo():
    runner = CliRunner()
    res = runner.invoke(app, ["inspect", "--repo-url", "https://github.com/evil/repo", "--no-upstream-tests"])
    assert res.exit_code != 0
    normalized = " ".join(res.output.split())
    assert "not in the challenge allowlist" in normalized
