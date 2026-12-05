"""Markdown report renderer and deterministic JSON/Markdown report writer."""

from __future__ import annotations

from pathlib import Path

from clicksmith.models import CandidateDecision, EvidenceReport
from clicksmith.security import redact_secrets


def render_markdown_report(report: EvidenceReport) -> str:
    """Render a human-readable Markdown evidence report strictly from verified records."""
    prov = report.provenance
    tv = prov.tool_versions
    lines: list[str] = [
        "# ClickSmith Validation & Provenance Evidence Report",
        "",
        f"- **Run ID:** `{prov.run_id}`",
        f"- **Created At (UTC):** `{prov.created_at}`",
        f"- **ClickSmith Version:** `{tv.clicksmith}`",
        f"- **Source Repository:** {prov.repo_url}",
        f"- **Baseline Commit SHA:** `{prov.baseline_sha}`",
        f"- **Checkout Clean:** `{prov.is_clean}`",
        f"- **Provider Mode:** `{prov.provider_mode}`",
        f"- **Python / Git / Harbor / Pytest:** `{tv.python}` | `{tv.git}` | `{tv.harbor}` | `{tv.pytest}`",
        f"- **Docker / Daemon Running:** `{tv.docker}` | `{tv.docker_daemon_running}`",
        "",
        "## Inventory Summary",
        "",
    ]
    for k, v in report.inventory_summary.items():
        lines.append(f"- **{k}:** `{v}`")

    if report.upstream_baseline_suite is not None:
        up = report.upstream_baseline_suite
        lines.extend(
            [
                "",
                "## Upstream Baseline Test Suite",
                "",
                f"- **Summary:** `{up.summary_line}` (exit code `{up.returncode}`)",
                f"- **Counts:** passed={up.passed}, failed={up.failed}, skipped={up.skipped}, xfailed={up.xfailed}, deselected={up.deselected}",
            ]
        )

    lines.extend(
        [
            "",
            "## Candidate Novelty & Overlap Decisions",
            "",
            "| Task ID | Decision | Overlap Score | Rationale |",
            "|---|---|---:|---|",
        ]
    )
    for cand in report.candidates:
        lines.append(
            f"| `{cand.task_id}` | **{cand.decision.value.upper()}** | {cand.overlap_score:.2f} | {cand.decision_reason} |"
        )

    lines.extend(
        [
            "",
            "## Packaged Harbor v0.25.x Tasks",
            "",
            "| Task ID | Schema Valid | Harbor Lint | Patch SHA-256 (prefix) | Package Path |",
            "|---|---|---|---|---|",
        ]
    )
    for pkg in report.packages:
        lint_str = "PASS" if pkg.harbor_lint_passed else f"FAIL ({len(pkg.harbor_lint_findings)})"
        lines.append(
            f"| `{pkg.task_id}` | `{pkg.schema_valid}` | {lint_str} | `{pkg.patch_sha256[:12]}` | `{pkg.package_dir}` |"
        )

    lines.extend(
        [
            "",
            "## Task Validation Outcomes",
            "",
            "| Task ID | Baseline F2P | Oracle F2P | Oracle P2P | Mutation Killed | Repeatability | Harbor Nop | Harbor Oracle | Local Gate |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
    )
    for val in report.validations:
        b = val.baseline_feature_tests
        of = val.oracle_feature_tests
        oreg = val.oracle_regression_tests
        mut = val.mutation
        b_str = f"fail {b.failed}/{b.passed + b.failed}" if b else "n/a"
        of_str = f"pass {of.passed}/{of.passed + of.failed}" if of else "n/a"
        or_str = f"pass {oreg.passed}/{oreg.passed + oreg.failed}" if oreg else "n/a"
        m_str = f"YES ({mut.failed_tests} failed)" if mut and mut.detected else "NO"
        nop_str = (
            f"{val.harbor_nop.status} (reward={val.harbor_nop.reward})"
            if val.harbor_nop
            else "not-run"
        )
        ora_str = (
            f"{val.harbor_oracle.status} (reward={val.harbor_oracle.reward})"
            if val.harbor_oracle
            else "not-run"
        )
        gate_str = "PASS" if val.quality_gate_passed else "FAIL"
        lines.append(
            f"| `{val.task_id}` | {b_str} | {of_str} | {or_str} | {m_str} | `{val.repeatability_verified}` | {nop_str} | {ora_str} | **{gate_str}** |"
        )

    accepted_count = sum(1 for c in report.candidates if c.decision == CandidateDecision.ACCEPT)
    lines.extend(
        [
            "",
            "## Overall Verdict",
            "",
            f"- **Accepted Tasks:** {accepted_count} / {len(report.candidates)} evaluated",
            f"- **Local Quality Gates (Baseline, Oracle, Regression, Mutation, Repeatability, Harbor Lint/Schema):** `{'PASS' if report.overall_local_gates_passed else 'FAIL'}`",
            f"- **Live Harbor Container Trials (`nop` + `oracle`):** `{'PASS' if report.overall_harbor_container_trials_passed else 'BLOCKED / NOT RUN'}`",
        ]
    )

    if report.blockers:
        lines.extend(["", "### Recorded Blockers", ""])
        for blocker in report.blockers:
            lines.append(f"- {blocker}")

    return redact_secrets("\n".join(lines) + "\n")


def write_evidence_outputs(
    report: EvidenceReport,
    reports_dir: Path,
) -> tuple[Path, Path]:
    """Write immutable per-run and latest JSON + Markdown evidence reports."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    run_dir = reports_dir / "runs" / report.provenance.run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    json_text = redact_secrets(report.model_dump_json(indent=2) + "\n")
    md_text = render_markdown_report(report)

    (run_dir / "evidence_report.json").write_text(json_text, encoding="utf-8", newline="\n")
    (run_dir / "evidence_report.md").write_text(md_text, encoding="utf-8", newline="\n")

    latest_json = reports_dir / "evidence_report.json"
    latest_md = reports_dir / "evidence_report.md"
    latest_json.write_text(json_text, encoding="utf-8", newline="\n")
    latest_md.write_text(md_text, encoding="utf-8", newline="\n")
    return latest_json, latest_md
