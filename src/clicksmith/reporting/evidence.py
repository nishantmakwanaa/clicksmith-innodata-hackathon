"""Evidence report builder and tool version collector."""

from __future__ import annotations

import platform
import sys

import clicksmith
from clicksmith.harbor.runner import check_harbor_availability
from clicksmith.models import (
    EvidenceReport,
    FeatureCandidate,
    HarborPackageManifest,
    ProvenanceRecord,
    PytestRunResult,
    RepoInventory,
    TaskValidationResult,
    ToolVersions,
)
from clicksmith.security import run_subprocess


def collect_tool_versions() -> ToolVersions:
    """Inspect real installed tool versions without inventing unavailable values."""
    git_res = run_subprocess(["git", "--version"], timeout_sec=10.0)
    git_ver = git_res.stdout.strip() if git_res.returncode == 0 else None

    docker_res = run_subprocess(["docker", "--version"], timeout_sec=10.0)
    docker_ver = docker_res.stdout.strip() if docker_res.returncode == 0 else None

    pytest_res = run_subprocess([sys.executable, "-m", "pytest", "--version"], timeout_sec=10.0)
    pytest_ver = pytest_res.stdout.strip().splitlines()[0] if pytest_res.returncode == 0 and pytest_res.stdout.strip() else None

    harbor_ver, docker_running = check_harbor_availability()

    return ToolVersions(
        clicksmith=clicksmith.__version__,
        python=platform.python_version(),
        git=git_ver,
        docker=docker_ver,
        docker_daemon_running=docker_running,
        harbor=harbor_ver,
        pytest=pytest_ver,
    )


def build_evidence_report(
    *,
    provenance: ProvenanceRecord,
    inventory: RepoInventory,
    upstream_baseline_suite: PytestRunResult | None,
    candidates: list[FeatureCandidate],
    packages: list[HarborPackageManifest],
    validations: list[TaskValidationResult],
) -> EvidenceReport:
    """Assemble the full provenance-rich EvidenceReport."""
    blockers: list[str] = []
    for val in validations:
        for b in val.blockers:
            if b not in blockers:
                blockers.append(b)

    all_local_passed = bool(validations) and all(v.quality_gate_passed for v in validations)
    all_harbor_passed = bool(validations) and all(
        v.harbor_nop is not None
        and v.harbor_nop.status == "completed"
        and v.harbor_nop.reward == 0.0
        and v.harbor_oracle is not None
        and v.harbor_oracle.status == "completed"
        and v.harbor_oracle.reward == 1.0
        for v in validations
    )

    return EvidenceReport(
        provenance=provenance,
        inventory_summary={
            "package_name": inventory.package_name,
            "source_module_count": len(inventory.source_files),
            "total_source_lines": inventory.total_source_lines,
            "public_export_count": len(inventory.public_exports),
            "test_file_count": len(inventory.test_files),
            "total_test_cases": inventory.total_test_cases,
            "doc_file_count": len(inventory.doc_files),
        },
        upstream_baseline_suite=upstream_baseline_suite,
        candidates=candidates,
        packages=packages,
        validations=validations,
        overall_local_gates_passed=all_local_passed,
        overall_harbor_container_trials_passed=all_harbor_passed,
        blockers=blockers,
    )
