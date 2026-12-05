"""Configuration loading, repository allowlist, and environment resolution."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator

from clicksmith.errors import RepositoryNotAllowedError

APPROVED_REPOSITORIES: dict[str, str] = {
    "pallets/click": "https://github.com/pallets/click",
    "colinhacks/zod": "https://github.com/colinhacks/zod",
    "open-source-parsers/jsoncpp": "https://github.com/open-source-parsers/jsoncpp",
}

_SHA_PATTERN = re.compile(r"^[0-9a-fA-F]{40}$")


def normalize_repo_url(url: str) -> str:
    """Normalize a GitHub repository URL or ``owner/repo`` shorthand for allowlist checks."""
    cleaned = url.strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    if cleaned in APPROVED_REPOSITORIES:
        return APPROVED_REPOSITORIES[cleaned]
    if cleaned.startswith("git@github.com:"):
        slug = cleaned.removeprefix("git@github.com:")
        return f"https://github.com/{slug}"
    return cleaned


def validate_approved_repo(url: str) -> str:
    """Verify ``url`` matches an approved challenge source repository."""
    normalized = normalize_repo_url(url)
    allowed = {v.lower(): v for v in APPROVED_REPOSITORIES.values()}
    canonical = allowed.get(normalized.lower())
    if canonical is None:
        raise RepositoryNotAllowedError(
            f"Repository {url!r} is not in the challenge allowlist: "
            f"{', '.join(APPROVED_REPOSITORIES.values())}"
        )
    return canonical


def is_valid_full_sha(value: str) -> bool:
    """Return True if ``value`` is a full 40-character hexadecimal Git SHA."""
    return bool(_SHA_PATTERN.match(value.strip()))


class ClickSmithConfig(BaseModel):
    """Runtime configuration for the ClickSmith pipeline."""

    repo_url: str = "https://github.com/pallets/click"
    ref: str = "HEAD"
    work_dir: Path = Path(".work")
    output_dir: Path = Path("generated_tasks")
    reports_dir: Path = Path("reports")
    provider_mode: Literal["auto", "offline", "live"] = "auto"
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"
    max_tasks: int = Field(default=5, ge=1, le=10)
    command_timeout_sec: float = Field(default=300.0, gt=0)
    harbor_timeout_sec: float = Field(default=600.0, gt=0)
    run_harbor_trials: bool = True

    @field_validator("repo_url")
    @classmethod
    def _validate_repo(cls, value: str) -> str:
        return validate_approved_repo(value)

    @classmethod
    def from_yaml_and_env(cls, config_path: Path | None = None) -> ClickSmithConfig:
        """Load configuration from an optional YAML file overlaid with env vars."""
        data: dict[str, object] = {}
        if config_path is not None and config_path.exists():
            loaded = yaml.safe_load(config_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update(loaded)

        from collections.abc import Callable

        env_overrides: dict[str, tuple[str, Callable[[str], object]]] = {
            "CLICKSMITH_REPO_URL": ("repo_url", str),
            "CLICKSMITH_REF": ("ref", str),
            "CLICKSMITH_WORK_DIR": ("work_dir", Path),
            "CLICKSMITH_OUTPUT_DIR": ("output_dir", Path),
            "CLICKSMITH_REPORTS_DIR": ("reports_dir", Path),
            "CLICKSMITH_PROVIDER_MODE": ("provider_mode", str),
            "CLICKSMITH_LLM_PROVIDER": ("llm_provider", str),
            "CLICKSMITH_LLM_MODEL": ("llm_model", str),
            "CLICKSMITH_LLM_BASE_URL": ("llm_base_url", str),
        }
        for env_key, (field_name, caster) in env_overrides.items():
            val = os.environ.get(env_key)
            if val:
                data[field_name] = caster(val)

        return cls.model_validate(data)

    def resolve_api_key(self) -> str | None:
        """Read provider credentials from environment variables only; never persist."""
        for env_name in (
            "CLICKSMITH_API_KEY",
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
            "GEMINI_API_KEY",
        ):
            val = os.environ.get(env_name, "").strip()
            if val:
                return val
        return None
