"""ClickSmith Typer CLI: doctor, inspect, generate, package, validate, report, run-all."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from clicksmith.config import ClickSmithConfig
from clicksmith.errors import ClickSmithError
from clicksmith.git_ops import ensure_pinned_checkout, verify_clean_checkout
from clicksmith.harbor.packaging import package_harbor_task
from clicksmith.llm.provider import build_provider
from clicksmith.models import (
    CandidateDecision,
    EvidenceReport,
    FeatureCandidate,
    GeneratedTaskArtifact,
    HarborPackageManifest,
    ProvenanceRecord,
    PytestRunResult,
    RepoInventory,
    TaskValidationResult,
)
from clicksmith.reporting.evidence import build_evidence_report, collect_tool_versions
from clicksmith.reporting.render import write_evidence_outputs
from clicksmith.repository_analysis.api_inventory import build_repo_inventory
from clicksmith.task_generation.candidates import generate_and_review_candidates
from clicksmith.task_generation.reference_patch import generate_reference_artifacts
from clicksmith.task_generation.specifications import build_task_spec
from clicksmith.task_generation.tests import build_feature_and_regression_tests
from clicksmith.validation.baseline import run_upstream_baseline_suite
from clicksmith.validation.quality_gates import validate_task_package

app = typer.Typer(
    name="clicksmith",
    help="Verified Coding Task Factory for Harbor v0.25.x.",
    no_args_is_help=True,
)
console = Console()


def _load_cfg(
    config: Path | None,
    repo_url: str | None = None,
    work_dir: Path | None = None,
    output_dir: Path | None = None,
    reports_dir: Path | None = None,
    provider_mode: str | None = None,
) -> ClickSmithConfig:
    cfg = ClickSmithConfig.from_yaml_and_env(config)
    updates: dict[str, object] = {}
    if repo_url is not None:
        updates["repo_url"] = repo_url
    if work_dir is not None:
        updates["work_dir"] = work_dir
    if output_dir is not None:
        updates["output_dir"] = output_dir
    if reports_dir is not None:
        updates["reports_dir"] = reports_dir
    if provider_mode is not None:
        updates["provider_mode"] = provider_mode
    if updates:
        cfg = ClickSmithConfig.model_validate({**cfg.model_dump(), **updates})
    return cfg


def _state_dir(cfg: ClickSmithConfig) -> Path:
    d = cfg.reports_dir / "state"
    d.mkdir(parents=True, exist_ok=True)
    return d


@app.command()
def doctor(
    config: Annotated[Path | None, typer.Option("--config", "-c", help="Path to YAML config.")] = None,
) -> None:
    """Check Python, Git, Docker, Harbor v0.25.x, pytest, and LLM provider readiness."""
    cfg = _load_cfg(config)
    tv = collect_tool_versions()
    provider = build_provider(cfg)

    table = Table(title="ClickSmith Environment Doctor")
    table.add_column("Component", style="cyan")
    table.add_column("Status / Version")
    table.add_row("ClickSmith", tv.clicksmith)
    table.add_row("Python", tv.python)
    table.add_row("Git", tv.git or "[red]missing[/red]")
    table.add_row("Pytest", tv.pytest or "[red]missing[/red]")
    table.add_row("Harbor CLI", tv.harbor or "[yellow]missing[/yellow]")
    table.add_row("Docker CLI", tv.docker or "[yellow]missing[/yellow]")
    table.add_row(
        "Docker Daemon",
        "[green]running[/green]" if tv.docker_daemon_running else "[yellow]stopped / unavailable[/yellow]",
    )
    table.add_row("Provider Mode", f"{provider.mode_label} (config={cfg.provider_mode})")
    table.add_row("Approved Target", cfg.repo_url)
    console.print(table)

    if not tv.git or not tv.pytest:
        raise typer.Exit(1)


@app.command()
def inspect(
    config: Annotated[Path | None, typer.Option("--config", "-c")] = None,
    repo_url: Annotated[str | None, typer.Option("--repo-url")] = None,
    work_dir: Annotated[Path | None, typer.Option("--work-dir")] = None,
    reports_dir: Annotated[Path | None, typer.Option("--reports-dir")] = None,
    run_upstream_tests: Annotated[bool, typer.Option("--run-upstream-tests/--no-upstream-tests")] = True,
) -> None:
    """Clone/verify the pinned baseline repository and build its structured inventory."""
    try:
        cfg = _load_cfg(config, repo_url=repo_url, work_dir=work_dir, reports_dir=reports_dir)
        provider = build_provider(cfg)
        tv = collect_tool_versions()
        repo_dir, sha = ensure_pinned_checkout(
            repo_url=cfg.repo_url,
            work_dir=cfg.work_dir,
            ref=cfg.ref,
        )
    except ClickSmithError as exc:
        console.print(f"[red]Inspect failed:[/red] {exc}")
        raise typer.Exit(1) from exc

    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    provenance = ProvenanceRecord(
        run_id=run_id,
        repo_url=cfg.repo_url,
        requested_ref=cfg.ref,
        baseline_sha=sha,
        checkout_path=str(repo_dir.resolve()),
        is_clean=True,
        provider_mode=provider.mode_label,
        tool_versions=tv,
    )
    inventory = build_repo_inventory(repo_dir, repo_url=cfg.repo_url, baseline_sha=sha)
    upstream_suite: PytestRunResult | None = None
    if run_upstream_tests:
        console.print("[cyan]Running upstream baseline test suite in isolated checkout...[/cyan]")
        upstream_suite = run_upstream_baseline_suite(repo_dir, sha, timeout_sec=cfg.command_timeout_sec)
        console.print(f"Upstream baseline: [bold]{upstream_suite.summary_line}[/bold]")

    state = _state_dir(cfg)
    (state / "provenance.json").write_text(provenance.model_dump_json(indent=2), encoding="utf-8")
    (state / "inventory.json").write_text(inventory.model_dump_json(indent=2), encoding="utf-8")
    if upstream_suite is not None:
        (state / "upstream_baseline.json").write_text(
            upstream_suite.model_dump_json(indent=2), encoding="utf-8"
        )

    console.print(
        f"[green]Pinned {cfg.repo_url} at {sha}[/green] "
        f"({len(inventory.source_files)} modules, {inventory.total_source_lines} LOC, "
        f"{inventory.total_test_cases} tests)."
    )


@app.command()
def generate(
    config: Annotated[Path | None, typer.Option("--config", "-c")] = None,
    work_dir: Annotated[Path | None, typer.Option("--work-dir")] = None,
    reports_dir: Annotated[Path | None, typer.Option("--reports-dir")] = None,
) -> None:
    """Propose feature candidates, enforce novelty checks, and generate specs/patches/tests."""
    cfg = _load_cfg(config, work_dir=work_dir, reports_dir=reports_dir)
    state = _state_dir(cfg)
    prov = ProvenanceRecord.model_validate_json((state / "provenance.json").read_text(encoding="utf-8"))
    inventory = RepoInventory.model_validate_json((state / "inventory.json").read_text(encoding="utf-8"))
    repo_dir = Path(prov.checkout_path)
    verify_clean_checkout(repo_dir)

    provider = build_provider(cfg)
    candidates = generate_and_review_candidates(
        repo_dir=repo_dir,
        inventory=inventory,
        provider=provider,
        max_tasks=cfg.max_tasks,
    )

    artifacts: list[GeneratedTaskArtifact] = []
    for cand in candidates:
        if cand.decision != CandidateDecision.ACCEPT:
            continue
        spec = build_task_spec(cand)
        patch_bundle = generate_reference_artifacts(repo_dir, cand)
        test_bundle = build_feature_and_regression_tests(cand)
        artifacts.append(
            GeneratedTaskArtifact(
                task_id=cand.task_id,
                spec=spec,
                reference_patch=patch_bundle.patch_text,
                patch_sha256=patch_bundle.patch_sha256,
                feature_test_relpath=test_bundle.relpath,
                feature_test_content=test_bundle.content,
                tests=test_bundle.classification,
                mutation_target_file=patch_bundle.mutation_target_file,
                mutation_description=patch_bundle.mutation_description,
                mutation_find=patch_bundle.mutation_find,
                mutation_replace=patch_bundle.mutation_replace,
            )
        )

    (state / "candidates.json").write_text(
        json.dumps([c.model_dump(mode="json") for c in candidates], indent=2),
        encoding="utf-8",
    )
    (state / "artifacts.json").write_text(
        json.dumps([a.model_dump(mode="json") for a in artifacts], indent=2),
        encoding="utf-8",
    )

    accepted = [c.task_id for c in candidates if c.decision == CandidateDecision.ACCEPT]
    rejected = [c.task_id for c in candidates if c.decision == CandidateDecision.REJECT]
    console.print(f"[green]Accepted ({len(accepted)}):[/green] {', '.join(accepted)}")
    console.print(f"[yellow]Rejected ({len(rejected)}):[/yellow] {', '.join(rejected)}")


@app.command()
def package(
    config: Annotated[Path | None, typer.Option("--config", "-c")] = None,
    output_dir: Annotated[Path | None, typer.Option("--output-dir")] = None,
    reports_dir: Annotated[Path | None, typer.Option("--reports-dir")] = None,
) -> None:
    """Package accepted feature tasks into Harbor v0.25.x task directories."""
    cfg = _load_cfg(config, output_dir=output_dir, reports_dir=reports_dir)
    state = _state_dir(cfg)
    prov = ProvenanceRecord.model_validate_json((state / "provenance.json").read_text(encoding="utf-8"))
    candidates = [
        FeatureCandidate.model_validate(item)
        for item in json.loads((state / "candidates.json").read_text(encoding="utf-8"))
    ]
    artifacts = [
        GeneratedTaskArtifact.model_validate(item)
        for item in json.loads((state / "artifacts.json").read_text(encoding="utf-8"))
    ]
    cand_by_id = {c.task_id: c for c in candidates}

    manifests: list[HarborPackageManifest] = []
    for artifact in artifacts:
        manifest = package_harbor_task(
            output_dir=cfg.output_dir,
            candidate=cand_by_id[artifact.task_id],
            artifact=artifact,
            repo_url=prov.repo_url,
            baseline_sha=prov.baseline_sha,
        )
        manifests.append(manifest)
        status = "lint PASS" if manifest.harbor_lint_passed else f"lint FAIL ({len(manifest.harbor_lint_findings)})"
        console.print(f"Packaged [bold]{manifest.task_id}[/bold] -> {manifest.package_dir} [{status}]")

    (state / "packages.json").write_text(
        json.dumps([m.model_dump(mode="json") for m in manifests], indent=2),
        encoding="utf-8",
    )


@app.command()
def validate(
    config: Annotated[Path | None, typer.Option("--config", "-c")] = None,
    reports_dir: Annotated[Path | None, typer.Option("--reports-dir")] = None,
    harbor_trials: Annotated[bool, typer.Option("--harbor-trials/--no-harbor-trials")] = True,
) -> None:
    """Run baseline, oracle, regression, mutation, repeatability, and Harbor checks."""
    cfg = _load_cfg(config, reports_dir=reports_dir)
    state = _state_dir(cfg)
    prov = ProvenanceRecord.model_validate_json((state / "provenance.json").read_text(encoding="utf-8"))
    artifacts = [
        GeneratedTaskArtifact.model_validate(item)
        for item in json.loads((state / "artifacts.json").read_text(encoding="utf-8"))
    ]
    manifests = [
        HarborPackageManifest.model_validate(item)
        for item in json.loads((state / "packages.json").read_text(encoding="utf-8"))
    ]
    manifest_by_id = {m.task_id: m for m in manifests}

    results: list[TaskValidationResult] = []
    jobs_dir = cfg.work_dir / "harbor_jobs" / prov.run_id
    for artifact in artifacts:
        console.print(f"[cyan]Validating {artifact.task_id}...[/cyan]")
        res = validate_task_package(
            source_repo=Path(prov.checkout_path),
            baseline_sha=prov.baseline_sha,
            artifact=artifact,
            manifest=manifest_by_id[artifact.task_id],
            jobs_dir=jobs_dir,
            run_harbor_trials=harbor_trials and cfg.run_harbor_trials,
            command_timeout_sec=cfg.command_timeout_sec,
            harbor_timeout_sec=cfg.harbor_timeout_sec,
        )
        results.append(res)
        console.print(
            f"  [bold]{res.task_id}[/bold]: local_gate={'PASS' if res.quality_gate_passed else 'FAIL'}, "
            f"mutation_killed={res.mutation.detected if res.mutation else False}, "
            f"harbor_lint={res.harbor_lint_passed}"
        )

    (state / "validations.json").write_text(
        json.dumps([r.model_dump(mode="json") for r in results], indent=2),
        encoding="utf-8",
    )

    if any(not r.quality_gate_passed for r in results):
        raise typer.Exit(1)


@app.command()
def report(
    config: Annotated[Path | None, typer.Option("--config", "-c")] = None,
    reports_dir: Annotated[Path | None, typer.Option("--reports-dir")] = None,
) -> None:
    """Render provenance-rich JSON and Markdown evidence reports."""
    cfg = _load_cfg(config, reports_dir=reports_dir)
    state = _state_dir(cfg)
    prov = ProvenanceRecord.model_validate_json((state / "provenance.json").read_text(encoding="utf-8"))
    inventory = RepoInventory.model_validate_json((state / "inventory.json").read_text(encoding="utf-8"))
    up_path = state / "upstream_baseline.json"
    upstream = PytestRunResult.model_validate_json(up_path.read_text(encoding="utf-8")) if up_path.exists() else None
    candidates = [
        FeatureCandidate.model_validate(item)
        for item in json.loads((state / "candidates.json").read_text(encoding="utf-8"))
    ]
    packages = [
        HarborPackageManifest.model_validate(item)
        for item in json.loads((state / "packages.json").read_text(encoding="utf-8"))
    ]
    validations = [
        TaskValidationResult.model_validate(item)
        for item in json.loads((state / "validations.json").read_text(encoding="utf-8"))
    ]

    ev: EvidenceReport = build_evidence_report(
        provenance=prov,
        inventory=inventory,
        upstream_baseline_suite=upstream,
        candidates=candidates,
        packages=packages,
        validations=validations,
    )
    json_path, md_path = write_evidence_outputs(ev, cfg.reports_dir)
    console.print(f"[green]Wrote JSON report:[/green] {json_path}")
    console.print(f"[green]Wrote Markdown report:[/green] {md_path}")


@app.command("run-all")
def run_all(
    config: Annotated[Path | None, typer.Option("--config", "-c")] = None,
    repo_url: Annotated[str | None, typer.Option("--repo-url")] = None,
    work_dir: Annotated[Path | None, typer.Option("--work-dir")] = None,
    output_dir: Annotated[Path | None, typer.Option("--output-dir")] = None,
    reports_dir: Annotated[Path | None, typer.Option("--reports-dir")] = None,
    harbor_trials: Annotated[bool, typer.Option("--harbor-trials/--no-harbor-trials")] = True,
) -> None:
    """Orchestrate the full ClickSmith pipeline end-to-end."""
    doctor(config=config)
    inspect(
        config=config,
        repo_url=repo_url,
        work_dir=work_dir,
        reports_dir=reports_dir,
        run_upstream_tests=True,
    )
    generate(config=config, work_dir=work_dir, reports_dir=reports_dir)
    package(config=config, output_dir=output_dir, reports_dir=reports_dir)
    try:
        validate(config=config, reports_dir=reports_dir, harbor_trials=harbor_trials)
    finally:
        report(config=config, reports_dir=reports_dir)
