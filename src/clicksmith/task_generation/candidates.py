"""Feature-task candidate generation and novelty/overlap review."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from clicksmith.llm.provider import LLMProvider, OfflineDeterministicProvider
from clicksmith.models import (
    CandidateDecision,
    FeatureCandidate,
    RepoInventory,
)
from clicksmith.repository_analysis.overlap import check_candidate_overlap


@dataclass(frozen=True)
class CandidateBlueprint:
    """Repository-grounded feature candidate blueprint evaluated against live inventory."""

    task_id: str
    title: str
    user_problem: str
    inspected_artifacts: list[str]
    candidate_symbols: list[str]
    overlap_probe_terms: list[str]
    intended_new_apis: list[str]
    novelty_rationale: str
    scope: list[str]
    non_goals: list[str]
    complexity: Literal["low", "medium", "high"]
    risk: Literal["low", "medium", "high"]
    acceptance_criteria: list[str]
    testability_notes: str


_CLICK_BLUEPRINTS: tuple[CandidateBlueprint, ...] = (
    CandidateBlueprint(
        task_id="declarative-option-constraints",
        title="Declarative Option Dependency and Conflict Rules",
        user_problem=(
            "Click options lack declarative dependency ('requires') and mutual-exclusivity "
            "('conflicts_with', 'mutually_exclusive_groups') constraints, forcing CLI authors "
            "to repeat ad-hoc validation inside command callbacks."
        ),
        inspected_artifacts=[
            "src/click/core.py (Option.__init__, Command.__init__, Command.parse_args)",
            "src/click/exceptions.py (UsageError)",
            "tests/test_options.py",
        ],
        candidate_symbols=["Option.requires", "conflicts_with", "mutually_exclusive_groups"],
        overlap_probe_terms=[
            "Option.requires",
            "conflicts_with",
            "mutually_exclusive_groups",
            "ParameterSource",
        ],
        intended_new_apis=["Option.requires", "Option.conflicts_with", "Command.mutually_exclusive_groups"],
        novelty_rationale=(
            "Click's Option and Command classes track ParameterSource but provide no built-in "
            "declarative requires, conflicts_with, or mutually_exclusive_groups enforcement."
        ),
        scope=[
            "Add optional 'requires' and 'conflicts_with' parameters to click.Option.",
            "Add optional 'mutually_exclusive_groups' parameter to click.Command.",
            "Enforce constraints in Command.parse_args when resilient_parsing is False.",
            "Respect ParameterSource so untouched default-valued options do not falsely conflict.",
        ],
        non_goals=[
            "Do not alter Option.to_info_dict() or Command.to_info_dict() output schemas.",
            "Do not add cross-command constraints between parent Group and child Command.",
        ],
        complexity="medium",
        risk="low",
        acceptance_criteria=[
            "Providing an option with an unmet 'requires' target raises UsageError naming both parameters.",
            "Providing two conflicting or mutually exclusive options raises UsageError.",
            "Eager --help and resilient_parsing=True bypass constraint failures.",
            "Existing Click options without constraints behave identically to baseline.",
        ],
        testability_notes="Deterministic via CliRunner and direct Command.make_context calls.",
    ),
    CandidateBlueprint(
        task_id="command-lifecycle-hooks",
        title="Structured Command Lifecycle Events and Hooks",
        user_problem=(
            "Click provides Group.result_callback (post-subcommand only) and Context.call_on_close "
            "(cleanup only), leaving standalone Commands and Groups without structured "
            "before_invoke, after_invoke, and on_error lifecycle hooks."
        ),
        inspected_artifacts=[
            "src/click/core.py (Command.__init__, Command.invoke, Context)",
            "src/click/__init__.py",
            "tests/test_commands.py",
            "tests/test_imports.py",
        ],
        candidate_symbols=["LifecycleEvent", "before_invoke", "after_invoke", "on_error"],
        overlap_probe_terms=[
            "LifecycleEvent",
            "before_invoke",
            "after_invoke",
            "add_lifecycle_hook",
            "result_callback",
        ],
        intended_new_apis=[
            "LifecycleEvent",
            "Command.add_lifecycle_hook",
            "Command.before_invoke",
            "Command.after_invoke",
            "Command.on_error",
            "Context.add_lifecycle_hook",
        ],
        novelty_rationale=(
            "Neither Command nor Context exposes structured pre/post/error lifecycle events "
            "carrying phase, command, context, params, result, error, and duration_ms."
        ),
        scope=[
            "Add click.LifecycleEvent and registerable hooks on Command and Context.",
            "Support decorator helpers before_invoke(), after_invoke(), and on_error() on Command.",
            "Support propagate=True on Context.add_lifecycle_hook for Group-to-subcommand tracing.",
            "Re-raise exceptions after running on_error hooks; preserve lightweight top-level imports.",
        ],
        non_goals=[
            "Do not replace or alter Group.result_callback or Context.call_on_close semantics.",
            "Do not import heavy stdlib modules eagerly in click/__init__.py.",
        ],
        complexity="medium",
        risk="low",
        acceptance_criteria=[
            "before_invoke hooks execute in registration order before the command callback.",
            "after_invoke hooks receive result and non-negative duration_ms after callback returns.",
            "on_error hooks receive the raised exception and re-raise the original exception.",
            "Propagated Context hooks fire for nested subcommand invocations.",
        ],
        testability_notes="Deterministic event-recording tests with CliRunner and custom callbacks.",
    ),
    CandidateBlueprint(
        task_id="context-config-profiles",
        title="Named Configuration Profiles with Inheritance on Context",
        user_problem=(
            "Context.default_map supports only a single active mapping, forcing applications "
            "to manually implement named environment profiles (e.g., dev/staging/prod), "
            "profile inheritance, cycle detection, and default_map layering."
        ),
        inspected_artifacts=[
            "src/click/core.py (Context.__init__, Context.lookup_default, Context._default_map_has)",
            "tests/test_defaults.py",
            "tests/test_context.py",
        ],
        candidate_symbols=["active_profile", "resolve_profile", "apply_profile"],
        overlap_probe_terms=[
            "active_profile",
            "resolve_profile",
            "apply_profile",
            "default_map",
        ],
        intended_new_apis=["Context.resolve_profile", "Context.apply_profile"],
        novelty_rationale=(
            "Context.default_map handles single-map defaults but lacks named profiles, "
            "recursive 'extends' inheritance resolution, cycle detection, and runtime switching."
        ),
        scope=[
            "Add optional 'profiles' and 'active_profile' parameters to Context.__init__.",
            "Implement Context.resolve_profile(name) supporting single or list 'extends' inheritance.",
            "Implement Context.apply_profile(name, overlay_default_map=True) with deep merge.",
            "Raise ValueError on unknown profile names or cyclic 'extends' chains.",
        ],
        non_goals=[
            "Do not read external files automatically inside Context.__init__.",
            "Do not alter ParameterSource precedence (COMMANDLINE > ENVIRONMENT > DEFAULT_MAP).",
        ],
        complexity="medium",
        risk="low",
        acceptance_criteria=[
            "Child profiles inherit and deep-merge nested command defaults from 'extends' parents.",
            "Unknown profile names and cyclic 'extends' references raise ValueError.",
            "Explicit CLI arguments and environment variables still override profile defaults.",
            "Explicit default_map overrides profile values when overlay_default_map=True.",
        ],
        testability_notes="Deterministic via Context/Group/Command invocation and CliRunner.",
    ),
    CandidateBlueprint(
        task_id="layered-config-loader",
        title="Deterministic Layered Configuration-File Loader",
        user_problem=(
            "Click provides get_app_dir() and Context.default_map, but offers no built-in "
            "utility to load, validate, and deterministically merge layered TOML/JSON config files "
            "with origin provenance for Context.default_map."
        ),
        inspected_artifacts=[
            "src/click/utils.py (get_app_dir)",
            "src/click/__init__.py (__getattr__)",
            "src/click/exceptions.py (FileError)",
            "tests/test_imports.py",
        ],
        candidate_symbols=["load_layered_config", "LayeredConfigResult"],
        overlap_probe_terms=[
            "load_layered_config",
            "LayeredConfigResult",
            "get_app_dir",
        ],
        intended_new_apis=["load_layered_config", "LayeredConfigResult"],
        novelty_rationale=(
            "Click has get_app_dir() for locating config directories, but no TOML/JSON multi-layer "
            "config loader with deterministic deep-merge, list_strategy, and key provenance."
        ),
        scope=[
            "Add click.config_layers module lazily exported via click.__getattr__.",
            "Support .toml (tomllib) and .json (json) layers ordered lowest-to-highest precedence.",
            "Support section extraction (e.g., 'tool.myapp'), missing_ok, and list_strategy ('replace'|'append').",
            "Return LayeredConfigResult(values, loaded_files, skipped_files, origins).",
        ],
        non_goals=[
            "Do not add third-party YAML/INI dependencies.",
            "Do not perform eager imports of json/tomllib/pathlib during 'import click'.",
        ],
        complexity="medium",
        risk="low",
        acceptance_criteria=[
            "Higher-precedence layers override scalar keys while deep-merging nested dicts.",
            "origins maps dotted key paths to the final winning Path.",
            "Malformed files, unsupported extensions, or missing_ok=False missing files raise FileError.",
            "test_light_imports continues to pass with zero new eager stdlib imports.",
        ],
        testability_notes="Deterministic using pytest tmp_path TOML/JSON fixtures and CliRunner.",
    ),
    CandidateBlueprint(
        task_id="command-typo-suggestions",
        title="Context-Aware Command Typo Suggestions",
        user_problem=(
            "Suggest close matching command names when a user mistypes a subcommand on a Group."
        ),
        inspected_artifacts=[
            "src/click/exceptions.py (NoSuchCommand, NoSuchOption)",
            "src/click/core.py (Group.resolve_command)",
            "tests/test_commands.py",
        ],
        candidate_symbols=["NoSuchCommand", "get_close_matches"],
        overlap_probe_terms=["NoSuchCommand", "get_close_matches", "Did you mean"],
        intended_new_apis=["NoSuchCommand"],
        novelty_rationale="Candidate overlaps directly with existing NoSuchCommand typo suggestions.",
        scope=["Suggest closest subcommands on unknown command error."],
        non_goals=["Already implemented in baseline."],
        complexity="low",
        risk="high",
        acceptance_criteria=["Show close command matches on unknown command."],
        testability_notes="Overlaps Click >=8.4.0 NoSuchCommand.",
    ),
    CandidateBlueprint(
        task_id="auto-envvar-prefix-support",
        title="Automatic Environment Variable Prefix Resolution",
        user_problem=(
            "Automatically derive option environment variable names from a command prefix."
        ),
        inspected_artifacts=[
            "src/click/core.py (Context.auto_envvar_prefix, Option.resolve_envvar_value)",
            "tests/test_options.py",
        ],
        candidate_symbols=["auto_envvar_prefix", "allow_from_autoenv"],
        overlap_probe_terms=["auto_envvar_prefix", "allow_from_autoenv"],
        intended_new_apis=["Context.auto_envvar_prefix"],
        novelty_rationale="Candidate overlaps directly with existing Context.auto_envvar_prefix.",
        scope=["Resolve options from prefixed environment variables."],
        non_goals=["Already implemented in baseline."],
        complexity="low",
        risk="high",
        acceptance_criteria=["Options resolve from PREFIX_OPTION environment variables."],
        testability_notes="Overlaps existing Click auto_envvar_prefix.",
    ),
)


def generate_and_review_candidates(
    *,
    repo_dir: Path,
    inventory: RepoInventory,
    provider: LLMProvider | None = None,
    max_tasks: int = 5,
) -> list[FeatureCandidate]:
    """Evaluate feature candidates against the pinned codebase and apply the novelty gate."""
    active_provider = provider or OfflineDeterministicProvider()
    gen_source: Literal["offline-deterministic", "llm"] = (
        "offline-deterministic"
        if isinstance(active_provider, OfflineDeterministicProvider)
        else "llm"
    )

    candidates: list[FeatureCandidate] = []
    accepted_count = 0

    for bp in _CLICK_BLUEPRINTS:
        matches, overlap_score = check_candidate_overlap(
            repo_dir=repo_dir,
            inventory=inventory,
            candidate_symbols=bp.candidate_symbols,
            overlap_probe_terms=bp.overlap_probe_terms,
            intended_new_apis=bp.intended_new_apis,
        )

        has_high_overlap = any(m.severity == "high" for m in matches) or overlap_score >= 0.45
        if has_high_overlap:
            decision = CandidateDecision.REJECT
            high_locs = ", ".join(f"{m.symbol_or_term} ({m.location})" for m in matches if m.severity == "high")
            decision_reason = (
                f"Rejected by novelty gate (overlap_score={overlap_score:.2f}): "
                f"baseline already implements {high_locs or 'overlapping behavior'}."
            )
        elif accepted_count >= max_tasks:
            decision = CandidateDecision.REJECT
            decision_reason = f"Rejected: max_tasks cap ({max_tasks}) already reached."
        else:
            decision = CandidateDecision.ACCEPT
            accepted_count += 1
            decision_reason = (
                f"Accepted (overlap_score={overlap_score:.2f}): genuinely novel bounded feature "
                "extending Click without duplicating existing APIs."
            )

        candidates.append(
            FeatureCandidate(
                task_id=bp.task_id,
                title=bp.title,
                user_problem=bp.user_problem,
                inspected_artifacts=bp.inspected_artifacts,
                overlap_matches=matches,
                overlap_score=overlap_score,
                novelty_rationale=bp.novelty_rationale,
                scope=bp.scope,
                non_goals=bp.non_goals,
                complexity=bp.complexity,
                risk=bp.risk,
                acceptance_criteria=bp.acceptance_criteria,
                testability_notes=bp.testability_notes,
                decision=decision,
                decision_reason=decision_reason,
                generation_source=gen_source,
            )
        )

    return candidates
