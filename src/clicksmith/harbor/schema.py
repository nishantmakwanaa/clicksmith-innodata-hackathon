"""Harbor v0.25.x schema helpers and task validation bindings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from clicksmith.errors import HarborPackagingError

HARBOR_SCHEMA_VERSION = "1.4"


def render_task_toml(
    *,
    task_id: str,
    title: str,
    repo_url: str,
    baseline_sha: str,
    patch_sha256: str,
    complexity: str,
    fail_to_pass_tests: list[str],
    pass_to_pass_files: list[str],
) -> str:
    """Build a Harbor v0.25.0-compliant ``task.toml`` using Harbor's TaskConfig when installed."""
    payload: dict[str, Any] = {
        "schema_version": HARBOR_SCHEMA_VERSION,
        "source": repo_url,
        "artifacts": ["/app"],
        "task": {
            "name": f"clicksmith/{task_id}",
            "version": "1.0.0",
            "description": title,
            "authors": [{"name": "ClickSmith"}],
        },
        "metadata": {
            "author_name": "ClickSmith",
            "difficulty": complexity,
            "category": "software_engineering",
            "tags": ["python", "click", "feature-development"],
            "baseline_sha": baseline_sha,
            "patch_sha256": patch_sha256,
            "fail_to_pass": fail_to_pass_tests,
            "pass_to_pass": pass_to_pass_files,
        },
        "verifier": {
            "environment_mode": "separate",
            "timeout_sec": 900.0,
        },
        "agent": {
            "timeout_sec": 900.0,
        },
        "environment": {
            "build_timeout_sec": 600.0,
        },
    }

    try:
        from harbor.models.task.config import TaskConfig

        cfg = TaskConfig.model_validate(payload)
        return str(cfg.model_dump_toml())
    except ImportError:
        import toml

        return str(toml.dumps(payload))


def validate_harbor_task_dir(task_dir: Path) -> bool:
    """Validate task directory structure and ``task.toml`` via Harbor v0.25.x ``Task``."""
    try:
        from harbor.models.task.task import Task

        if not Task.is_valid_dir(task_dir):
            return False
        Task(task_dir)
        return True
    except ImportError as exc:
        raise HarborPackagingError(
            "harbor package is not installed; cannot validate Harbor task schema."
        ) from exc
    except Exception:
        return False


def lint_harbor_task(task_dir: Path) -> tuple[bool, list[str]]:
    """Run Harbor v0.25.x's built-in ``lint_task`` rules against ``task_dir``."""
    try:
        from harbor.lint import lint_task
        from harbor.lint.models import DEFAULT_RULES

        findings = lint_task(task_dir.resolve(), selected_rules=set(DEFAULT_RULES))
        messages = [
            f"[{f.rule.value}] {Path(f.path).name}"
            + (f":{f.line}" if f.line else "")
            + f": {f.message}"
            for f in findings
        ]
        return (len(messages) == 0), messages
    except ImportError as exc:
        raise HarborPackagingError(
            "harbor package is not installed; cannot run harbor lint."
        ) from exc
