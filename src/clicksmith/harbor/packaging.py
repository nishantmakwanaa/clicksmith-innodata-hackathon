"""Harbor v0.25.x task package generator."""

from __future__ import annotations

import os
from pathlib import Path

from clicksmith.errors import HarborPackagingError
from clicksmith.harbor.schema import (
    lint_harbor_task,
    render_task_toml,
    validate_harbor_task_dir,
)
from clicksmith.models import (
    FeatureCandidate,
    GeneratedTaskArtifact,
    HarborPackageManifest,
)
from clicksmith.security import ensure_within_directory


def _write_lf(path: Path, content: str, *, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)
    if executable and os.name != "nt":
        path.chmod(0o755)


def package_harbor_task(
    *,
    output_dir: Path,
    candidate: FeatureCandidate,
    artifact: GeneratedTaskArtifact,
    repo_url: str,
    baseline_sha: str,
) -> HarborPackageManifest:
    """Write a complete Harbor v0.25.x task package and validate schema + lint."""
    output_dir.mkdir(parents=True, exist_ok=True)
    task_dir = ensure_within_directory(output_dir, artifact.task_id)
    task_dir.mkdir(parents=True, exist_ok=True)

    # 1. instruction.md & task.toml & README & .gitignore
    _write_lf(task_dir / "instruction.md", artifact.spec.to_instruction_markdown())
    task_toml = render_task_toml(
        task_id=artifact.task_id,
        title=artifact.spec.title,
        repo_url=repo_url,
        baseline_sha=baseline_sha,
        patch_sha256=artifact.patch_sha256,
        complexity=candidate.complexity,
        fail_to_pass_tests=artifact.tests.fail_to_pass_tests,
        pass_to_pass_files=artifact.tests.pass_to_pass_files,
    )
    _write_lf(task_dir / "task.toml", task_toml)
    _write_lf(
        task_dir / "README.md",
        (
            f"# {artifact.spec.title}\n\n"
            f"- Task ID: `{artifact.task_id}`\n"
            f"- Source: `{repo_url}`\n"
            f"- Pinned baseline SHA: `{baseline_sha}`\n"
            f"- Reference patch SHA-256: `{artifact.patch_sha256}`\n"
        ),
    )
    _write_lf(task_dir / ".gitignore", "__pycache__/\n*.pyc\n.pytest_cache/\n")

    # 2. environment/Dockerfile (agent container, no tests/solutions leaked)
    env_dockerfile = (
        "FROM python:3.12-slim\n\n"
        "RUN apt-get update \\\n"
        "    && apt-get install -y --no-install-recommends git \\\n"
        "    && rm -rf /var/lib/apt/lists/*\n\n"
        f"RUN git clone {repo_url}.git /app \\\n"
        f"    && git -C /app checkout --detach {baseline_sha} \\\n"
        "    && pip install --no-cache-dir --no-deps --no-build-isolation -e /app\n\n"
        "WORKDIR /app\n"
    )
    _write_lf(task_dir / "environment" / "Dockerfile", env_dockerfile)

    # 3. solution/reference.patch + solution/solve.sh (hidden from agent image)
    _write_lf(task_dir / "solution" / "reference.patch", artifact.reference_patch)
    solve_sh = (
        "#!/bin/bash\n"
        "set -euo pipefail\n\n"
        "cd /app\n"
        "git apply --check /solution/reference.patch\n"
        "git apply /solution/reference.patch\n"
    )
    _write_lf(task_dir / "solution" / "solve.sh", solve_sh, executable=True)

    # 4. tests/Dockerfile + feature test + tests/test.sh (separate verifier)
    verifier_dockerfile = (
        "FROM python:3.12-slim\n\n"
        "COPY --from=ghcr.io/astral-sh/uv:0.9.7 /uv /usr/local/bin/uv\n\n"
        "RUN uv pip install --system pytest==8.4.1 pytest-json-ctrf==0.3.5\n\n"
        "WORKDIR /app\n\n"
        "COPY . /tests/\n"
    )
    _write_lf(task_dir / "tests" / "Dockerfile", verifier_dockerfile)

    feature_test_filename = Path(artifact.feature_test_relpath).name
    _write_lf(task_dir / "tests" / feature_test_filename, artifact.feature_test_content)

    regression_targets = " ".join(f"/app/{p}" for p in artifact.tests.pass_to_pass_files)
    test_sh = (
        "#!/bin/bash\n"
        "set -uo pipefail\n\n"
        "mkdir -p /logs/verifier\n"
        "cd /app\n"
        f"cp /tests/{feature_test_filename} /app/{artifact.feature_test_relpath}\n"
        "PYTHONPATH=/app/src pytest \\\n"
        "  --ctrf /logs/verifier/ctrf.json \\\n"
        f"  /app/{artifact.feature_test_relpath} \\\n"
        f"  {regression_targets} \\\n"
        "  -rA\n"
        "status=$?\n"
        'if [ "$status" -eq 0 ]; then\n'
        "  echo 1 > /logs/verifier/reward.txt\n"
        "else\n"
        "  echo 0 > /logs/verifier/reward.txt\n"
        "fi\n"
        "exit 0\n"
    )
    _write_lf(task_dir / "tests" / "test.sh", test_sh, executable=True)

    schema_valid = validate_harbor_task_dir(task_dir)
    if not schema_valid:
        raise HarborPackagingError(
            f"Generated Harbor task at {task_dir} failed Harbor Task.is_valid_dir()."
        )
    lint_passed, lint_findings = lint_harbor_task(task_dir)

    try:
        display_dir = task_dir.relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        display_dir = task_dir.as_posix()

    return HarborPackageManifest(
        task_id=artifact.task_id,
        package_dir=display_dir,
        baseline_sha=baseline_sha,
        patch_sha256=artifact.patch_sha256,
        harbor_lint_passed=lint_passed,
        harbor_lint_findings=lint_findings,
        schema_valid=schema_valid,
    )
