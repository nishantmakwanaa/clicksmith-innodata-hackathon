"""Security, path containment, secret redaction, and safe subprocess utilities."""

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from clicksmith.errors import PathSafetyError

_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"sk-[A-Za-z0-9_-]{16,}"), "[REDACTED_OPENAI_KEY]"),
    (re.compile(r"AIza[0-9A-Za-z_-]{20,}"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"ghp_[A-Za-z0-9]{20,}"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "[REDACTED_GITHUB_TOKEN]"),
    (
        re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-+/=]{12,}"),
        r"\1[REDACTED_TOKEN]",
    ),
    (
        re.compile(
            r"(?i)((?:api[_-]?key|token|secret|password)\s*[:=]\s*['\"]?)"
            r"([A-Za-z0-9._\-+/=]{8,})"
        ),
        r"\1[REDACTED]",
    ),
)

SECRET_ENV_NAMES: tuple[str, ...] = (
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "CLICKSMITH_API_KEY",
    "GITHUB_TOKEN",
    "GH_TOKEN",
)


@dataclass(frozen=True)
class CommandResult:
    """Captured output of a subprocess execution."""

    args: list[str]
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False


def ensure_within_directory(base_dir: Path, target_path: Path | str) -> Path:
    """Ensure ``target_path`` resolves inside ``base_dir`` to block path traversal."""
    resolved_base = base_dir.resolve()
    candidate = Path(target_path)
    resolved_target = (
        candidate.resolve() if candidate.is_absolute() else (resolved_base / candidate).resolve()
    )
    if not resolved_target.is_relative_to(resolved_base):
        raise PathSafetyError(
            f"Path {target_path!r} escapes workspace boundary {resolved_base}."
        )
    return resolved_target


def redact_secrets(text: str, extra_values: Sequence[str] | None = None) -> str:
    """Scrub known secret tokens and active secret environment values from text."""
    redacted = text
    for env_name in SECRET_ENV_NAMES:
        val = os.environ.get(env_name, "").strip()
        if len(val) >= 6:
            redacted = redacted.replace(val, f"[REDACTED_{env_name}]")
    for val in extra_values or ():
        if val and len(val) >= 6:
            redacted = redacted.replace(val, "[REDACTED]")
    for pattern, replacement in _SECRET_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


def run_subprocess(
    args: Sequence[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout_sec: float = 300.0,
) -> CommandResult:
    """Run a command without shell interpolation, capturing stdout/stderr safely."""
    arg_list = [str(a) for a in args]
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    try:
        completed = subprocess.run(
            arg_list,
            cwd=str(cwd) if cwd else None,
            env=merged_env,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        return CommandResult(
            args=arg_list,
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
            timed_out=False,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return CommandResult(
            args=arg_list,
            returncode=124,
            stdout=stdout,
            stderr=stderr + f"\nCommand timed out after {timeout_sec}s.",
            timed_out=True,
        )
