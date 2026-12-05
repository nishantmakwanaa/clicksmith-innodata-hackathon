"""Behavior-sensitivity mutation validation for generated tasks."""

from __future__ import annotations

from pathlib import Path

from clicksmith.errors import ValidationGateError
from clicksmith.git_ops import apply_unified_patch, isolated_baseline_copy
from clicksmith.models import GeneratedTaskArtifact, MutationResult
from clicksmith.validation.baseline import run_pytest_in_repo


def run_mutation_check(
    source_repo: Path,
    baseline_sha: str,
    artifact: GeneratedTaskArtifact,
    *,
    timeout_sec: float = 120.0,
) -> MutationResult:
    """Apply reference patch, inject a meaningful behavior mutation, and verify tests catch it."""
    with isolated_baseline_copy(source_repo, baseline_sha, prefix="clicksmith-mut-") as iso:
        apply_unified_patch(iso, artifact.reference_patch)

        target_file = iso / artifact.mutation_target_file
        original_text = target_file.read_text(encoding="utf-8")
        if artifact.mutation_find not in original_text:
            raise ValidationGateError(
                f"Mutation anchor not found in {artifact.mutation_target_file} for {artifact.task_id}."
            )
        mutated_text = original_text.replace(artifact.mutation_find, artifact.mutation_replace, 1)
        target_file.write_text(mutated_text, encoding="utf-8", newline="\n")

        test_path = iso / artifact.feature_test_relpath
        test_path.parent.mkdir(parents=True, exist_ok=True)
        test_path.write_text(artifact.feature_test_content, encoding="utf-8", newline="\n")

        res = run_pytest_in_repo(
            iso,
            [artifact.feature_test_relpath],
            phase="mutation_check",
            timeout_sec=timeout_sec,
        )
        text = res.raw_output_tail
        syntax_broken = "SyntaxError:" in text or "IndentationError:" in text
        detected = (res.returncode != 0) and (res.failed > 0) and (not syntax_broken)

        return MutationResult(
            task_id=artifact.task_id,
            target_file=artifact.mutation_target_file,
            description=artifact.mutation_description,
            detected=detected,
            returncode=res.returncode,
            failed_tests=res.failed,
            passed_tests=res.passed,
            summary_line=res.summary_line,
        )
