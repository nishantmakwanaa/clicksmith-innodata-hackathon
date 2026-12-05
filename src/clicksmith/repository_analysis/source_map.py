"""Source tree mapping for source, tests, and documentation."""

from __future__ import annotations

from pathlib import Path


def discover_source_files(repo_dir: Path) -> list[Path]:
    """List Python source files under ``src/`` sorted deterministically."""
    src_root = repo_dir / "src"
    if not src_root.is_dir():
        return []
    return sorted(p for p in src_root.rglob("*.py") if p.is_file())


def discover_test_files(repo_dir: Path) -> list[Path]:
    """List pytest test files under ``tests/`` sorted deterministically."""
    tests_root = repo_dir / "tests"
    if not tests_root.is_dir():
        return []
    return sorted(
        p for p in tests_root.rglob("test_*.py") if p.is_file()
    )


def discover_doc_files(repo_dir: Path) -> list[Path]:
    """List documentation files under ``docs/`` and top-level READMEs."""
    docs: list[Path] = []
    readme = repo_dir / "README.md"
    if readme.is_file():
        docs.append(readme)
    docs_root = repo_dir / "docs"
    if docs_root.is_dir():
        docs.extend(
            sorted(
                p
                for p in docs_root.rglob("*")
                if p.is_file() and p.suffix in {".md", ".rst", ".txt"}
            )
        )
    return docs
