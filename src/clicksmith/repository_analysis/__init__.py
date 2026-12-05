"""Repository inspection, API/test inventory, and overlap detection."""

from clicksmith.repository_analysis.api_inventory import (
    analyze_python_module,
    build_repo_inventory,
    extract_public_exports,
)
from clicksmith.repository_analysis.overlap import check_candidate_overlap

__all__ = [
    "analyze_python_module",
    "build_repo_inventory",
    "check_candidate_overlap",
    "extract_public_exports",
]
