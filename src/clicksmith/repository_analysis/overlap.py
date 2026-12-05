"""Novelty and overlap detection against the inspected repository inventory and source."""

from __future__ import annotations

import re
from pathlib import Path

from clicksmith.models import OverlapMatch, RepoInventory


def check_candidate_overlap(
    *,
    repo_dir: Path,
    inventory: RepoInventory,
    candidate_symbols: list[str],
    overlap_probe_terms: list[str],
    intended_new_apis: list[str],
) -> tuple[list[OverlapMatch], float]:
    """Compare candidate feature concepts and proposed APIs against baseline code and tests.

    Returns ``(matches, overlap_score)`` where higher scores indicate closer overlap
    with already-implemented baseline behavior.
    """
    matches: list[OverlapMatch] = []
    seen_keys: set[tuple[str, str]] = set()

    symbol_lookup: dict[str, tuple[str, str]] = {}
    for mod in inventory.source_files:
        for sym in mod.symbols:
            symbol_lookup[sym.name.lower()] = (mod.path, sym.signature)

    # Check if proposed new APIs already exist directly in the codebase
    for api in intended_new_apis:
        hit = symbol_lookup.get(api.lower())
        if hit is not None:
            key = (hit[0], api)
            if key not in seen_keys:
                seen_keys.add(key)
                matches.append(
                    OverlapMatch(
                        location=hit[0],
                        symbol_or_term=api,
                        reason=f"Proposed API {api!r} already exists ({hit[1]}).",
                        severity="high",
                    )
                )

    # Scan source files for probe terms indicating existing baseline functionality
    src_files = sorted((repo_dir / "src").rglob("*.py")) if (repo_dir / "src").is_dir() else []
    for term in overlap_probe_terms:
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        for src_path in src_files:
            text = src_path.read_text(encoding="utf-8", errors="replace")
            if pattern.search(text):
                rel = src_path.relative_to(repo_dir).as_posix()
                key = (rel, term)
                if key not in seen_keys:
                    seen_keys.add(key)
                    # Determine severity based on whether it's an exact feature mechanism
                    is_direct = term.lower() in {s.lower() for s in candidate_symbols}
                    matches.append(
                        OverlapMatch(
                            location=rel,
                            symbol_or_term=term,
                            reason=(
                                f"Baseline already implements {term!r} in {rel}."
                                if is_direct
                                else f"Related extension/reference {term!r} found in {rel}."
                            ),
                            severity="high" if is_direct else "low",
                        )
                    )
                break

    if not matches:
        return [], 0.0

    weight = {"low": 0.12, "medium": 0.30, "high": 0.55}
    raw_score = sum(weight[m.severity] for m in matches)
    return matches, min(1.0, round(raw_score, 2))
