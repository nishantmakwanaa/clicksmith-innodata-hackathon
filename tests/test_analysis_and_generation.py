"""Tests for AST inventory, overlap detection, specs, and offline/mock LLM mode."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from clicksmith.config import ClickSmithConfig
from clicksmith.errors import LLMProviderError
from clicksmith.llm.provider import OfflineDeterministicProvider, build_provider
from clicksmith.models import CandidateDecision, FeatureCandidate
from clicksmith.repository_analysis.api_inventory import build_repo_inventory
from clicksmith.repository_analysis.overlap import check_candidate_overlap
from clicksmith.task_generation.specifications import build_task_spec


def _build_mini_click_repo(root: Path) -> str:
    (root / "src" / "mini").mkdir(parents=True)
    (root / "tests").mkdir(parents=True)
    (root / "docs").mkdir(parents=True)
    (root / "src" / "mini" / "__init__.py").write_text(
        "from .core import Command as Command\n", encoding="utf-8"
    )
    (root / "src" / "mini" / "core.py").write_text(
        "class Command:\n"
        "    def __init__(self, name):\n"
        "        self.name = name\n"
        "    def parse_args(self, args):\n"
        "        return args\n",
        encoding="utf-8",
    )
    (root / "src" / "mini" / "exceptions.py").write_text(
        "class NoSuchCommand(Exception):\n"
        "    '''Suggests close matches via get_close_matches.'''\n",
        encoding="utf-8",
    )
    (root / "tests" / "test_core.py").write_text(
        "import pytest\n\n"
        "@pytest.fixture\n"
        "def runner():\n"
        "    return object()\n\n"
        "def test_basic():\n"
        "    assert True\n",
        encoding="utf-8",
    )
    (root / "docs" / "intro.md").write_text("# Mini\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@e.com"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=root, check=True)
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()


def test_inventory_and_overlap_detection(tmp_path: Path):
    sha = _build_mini_click_repo(tmp_path)
    inv = build_repo_inventory(
        tmp_path,
        repo_url="https://github.com/pallets/click",
        baseline_sha=sha,
        package_name="mini",
    )
    assert inv.public_exports == ["Command"]
    assert inv.total_test_cases == 1
    assert len(inv.doc_files) == 1

    matches_existing, score_existing = check_candidate_overlap(
        repo_dir=tmp_path,
        inventory=inv,
        candidate_symbols=["NoSuchCommand"],
        overlap_probe_terms=["NoSuchCommand", "get_close_matches"],
        intended_new_apis=["NoSuchCommand"],
    )
    assert score_existing >= 0.45
    assert any(m.severity == "high" for m in matches_existing)

    matches_novel, score_novel = check_candidate_overlap(
        repo_dir=tmp_path,
        inventory=inv,
        candidate_symbols=["requires", "conflicts_with"],
        overlap_probe_terms=["requires", "conflicts_with"],
        intended_new_apis=["Option.requires"],
    )
    assert score_novel == 0.0
    assert matches_novel == []


def test_offline_provider_and_spec_does_not_leak_patch():
    cfg = ClickSmithConfig(provider_mode="offline")
    provider = build_provider(cfg)
    assert isinstance(provider, OfflineDeterministicProvider)
    assert provider.mode_label == "offline-deterministic"

    with pytest.raises(LLMProviderError):
        provider.complete_structured(
            system_prompt="s",
            user_prompt="u",
            schema_model=FeatureCandidate,
        )

    cand = FeatureCandidate(
        task_id="declarative-option-constraints",
        title="Declarative Option Dependency and Conflict Rules",
        user_problem="Need declarative constraints.",
        overlap_score=0.1,
        novelty_rationale="Novel.",
        non_goals=["No info_dict changes"],
        acceptance_criteria=["Raises UsageError on conflict."],
        testability_notes="CliRunner",
        decision=CandidateDecision.ACCEPT,
        decision_reason="Accepted",
    )
    spec = build_task_spec(cand)
    md = spec.to_instruction_markdown()
    assert "Declarative Option Dependency and Conflict Rules" in md
    assert "diff --git" not in md
    assert "_validate_parameter_constraints" not in md
