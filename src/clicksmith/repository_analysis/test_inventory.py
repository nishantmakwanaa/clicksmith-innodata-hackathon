"""AST-based test suite inventory for Click."""

from __future__ import annotations

import ast
from pathlib import Path

from clicksmith.models import TestFileInfo
from clicksmith.repository_analysis.source_map import discover_test_files


def analyze_test_file(path: Path, repo_dir: Path) -> TestFileInfo:
    """Extract test names and pytest fixtures from a test file."""
    text = path.read_text(encoding="utf-8", errors="replace")
    rel_path = path.relative_to(repo_dir).as_posix()
    test_names: list[str] = []
    fixtures: list[str] = []

    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError:
        return TestFileInfo(path=rel_path, line_count=len(text.splitlines()))

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("test_"):
                test_names.append(node.name)
            for dec in node.decorator_list:
                dec_src = ast.unparse(dec)
                if "fixture" in dec_src:
                    fixtures.append(node.name)

    return TestFileInfo(
        path=rel_path,
        line_count=len(text.splitlines()),
        test_names=sorted(set(test_names)),
        fixtures=sorted(set(fixtures)),
    )


def build_test_inventory(repo_dir: Path) -> list[TestFileInfo]:
    """Analyze all pytest files in the repository."""
    return [analyze_test_file(path, repo_dir) for path in discover_test_files(repo_dir)]
