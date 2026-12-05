"""AST-based Python source and public API inventory."""

from __future__ import annotations

import ast
from pathlib import Path

from clicksmith.git_ops import get_recent_commits
from clicksmith.models import ModuleInfo, RepoInventory, SymbolInfo
from clicksmith.repository_analysis.source_map import (
    discover_doc_files,
    discover_source_files,
)
from clicksmith.repository_analysis.test_inventory import build_test_inventory


def _format_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args = [arg.arg for arg in node.args.posonlyargs]
    if args:
        args.append("/")
    args.extend(arg.arg for arg in node.args.args)
    if node.args.vararg:
        args.append(f"*{node.args.vararg.arg}")
    elif node.args.kwonlyargs:
        args.append("*")
    args.extend(arg.arg for arg in node.args.kwonlyargs)
    if node.args.kwarg:
        args.append(f"**{node.args.kwarg.arg}")
    return f"({', '.join(args)})"


def _doc_summary(node: ast.AST) -> str:
    doc = ast.get_docstring(node) if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) else None
    if not doc:
        return ""
    first_line = doc.strip().splitlines()[0].strip()
    return first_line[:160]


def analyze_python_module(path: Path, repo_dir: Path) -> ModuleInfo:
    """Parse a Python module via AST to extract classes, functions, and signatures."""
    text = path.read_text(encoding="utf-8", errors="replace")
    rel_path = path.relative_to(repo_dir).as_posix()
    src_rel = path.relative_to(repo_dir / "src").with_suffix("").as_posix()
    module_name = src_rel.replace("/", ".").removesuffix(".__init__")

    classes: list[str] = []
    functions: list[str] = []
    symbols: list[SymbolInfo] = []

    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError:
        return ModuleInfo(
            path=rel_path,
            module_name=module_name,
            line_count=len(text.splitlines()),
        )

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            classes.append(node.name)
            symbols.append(
                SymbolInfo(
                    name=node.name,
                    kind="class",
                    module=module_name,
                    lineno=node.lineno,
                    signature=f"class {node.name}",
                    docstring_summary=_doc_summary(node),
                    is_public=not node.name.startswith("_"),
                )
            )
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    symbols.append(
                        SymbolInfo(
                            name=f"{node.name}.{child.name}",
                            kind="method",
                            module=module_name,
                            lineno=child.lineno,
                            signature=_format_signature(child),
                            docstring_summary=_doc_summary(child),
                            is_public=not node.name.startswith("_") and not child.name.startswith("_"),
                        )
                    )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(node.name)
            symbols.append(
                SymbolInfo(
                    name=node.name,
                    kind="function",
                    module=module_name,
                    lineno=node.lineno,
                    signature=_format_signature(node),
                    docstring_summary=_doc_summary(node),
                    is_public=not node.name.startswith("_"),
                )
            )

    return ModuleInfo(
        path=rel_path,
        module_name=module_name,
        line_count=len(text.splitlines()),
        classes=classes,
        functions=functions,
        symbols=symbols,
    )


def extract_public_exports(repo_dir: Path, package_name: str = "click") -> list[str]:
    """Extract re-exported public symbols from ``src/<package>/__init__.py``."""
    init_file = repo_dir / "src" / package_name / "__init__.py"
    if not init_file.is_file():
        return []
    tree = ast.parse(init_file.read_text(encoding="utf-8", errors="replace"))
    exports: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                name = alias.asname or alias.name
                if not name.startswith("_"):
                    exports.append(name)
    return sorted(set(exports))


def build_repo_inventory(
    repo_dir: Path,
    *,
    repo_url: str,
    baseline_sha: str,
    package_name: str = "click",
) -> RepoInventory:
    """Build a complete structured inventory of sources, public APIs, tests, docs, and commits."""
    source_modules = [
        analyze_python_module(path, repo_dir) for path in discover_source_files(repo_dir)
    ]
    test_files = build_test_inventory(repo_dir)
    doc_files = [p.relative_to(repo_dir).as_posix() for p in discover_doc_files(repo_dir)]
    commits = get_recent_commits(repo_dir, limit=15)

    return RepoInventory(
        repo_url=repo_url,
        baseline_sha=baseline_sha,
        package_name=package_name,
        source_files=source_modules,
        public_exports=extract_public_exports(repo_dir, package_name),
        test_files=test_files,
        doc_files=doc_files,
        recent_commits=commits,
        total_source_lines=sum(m.line_count for m in source_modules),
        total_test_cases=sum(len(t.test_names) for t in test_files),
    )
