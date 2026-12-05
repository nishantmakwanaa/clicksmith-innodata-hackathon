"""Explicit domain exceptions for ClickSmith."""


class ClickSmithError(Exception):
    """Base error for all ClickSmith pipeline failures."""


class RepositoryNotAllowedError(ClickSmithError):
    """Raised when a repository URL is not on the challenge allowlist."""


class GitOperationError(ClickSmithError):
    """Raised when a Git command fails or returns invalid state."""


class DirtyCheckoutError(GitOperationError):
    """Raised when a pinned repository checkout contains uncommitted changes."""


class PathSafetyError(ClickSmithError):
    """Raised when a path escapes the configured workspace boundary."""


class LLMProviderError(ClickSmithError):
    """Raised when an LLM provider call fails or returns invalid structured output."""


class PatchApplicationError(ClickSmithError):
    """Raised when a reference patch fails to apply cleanly to the baseline."""


class HarborPackagingError(ClickSmithError):
    """Raised when Harbor task packaging or schema validation fails."""


class ValidationGateError(ClickSmithError):
    """Raised when one or more required validation gates fail."""
