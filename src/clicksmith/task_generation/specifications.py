"""Agent-facing task specification builder (never leaks reference patches)."""

from __future__ import annotations

from clicksmith.models import FeatureCandidate, TaskSpec

_SPEC_DETAILS: dict[str, dict[str, object]] = {
    "declarative-option-constraints": {
        "problem_context": (
            "In Click, option relationships such as dependencies (e.g., '--ssl-key' requires "
            "'--ssl-cert') and mutual exclusivity (e.g., '--json' conflicts with '--yaml') must "
            "currently be coded imperatively inside each command callback. Add first-class "
            "declarative constraint rules to Option and Command."
        ),
        "expected_behavior": [
            "Option accepts optional 'requires' and 'conflicts_with' parameter names (a single string or sequence of strings).",
            "Command accepts optional 'mutually_exclusive_groups' (a sequence of parameter-name sequences).",
            "During Command.parse_args, active parameters are validated against all declared rules and raise click.UsageError on violation.",
            "Parameters that retain their implicit default value (ParameterSource.DEFAULT) or boolean flags set to False do not count as active.",
        ],
        "api_cli_contract": [
            "click.Option(..., requires: str | Sequence[str] | None = None, conflicts_with: str | Sequence[str] | None = None)",
            "@click.option(..., requires=..., conflicts_with=...)",
            "click.Command(..., mutually_exclusive_groups: Sequence[Sequence[str]] | None = None)",
            "@click.command(..., mutually_exclusive_groups=...)",
        ],
        "requirements": [
            "Normalize string inputs into tuples of parameter names on Option.requires and Option.conflicts_with.",
            "Validate constraint declarations on Option.__init__ (reject empty names or self-references with ValueError).",
            "Validate unknown constraint target names during Command.parse_args and raise UsageError.",
            "Raise click.UsageError (via ctx.fail) when a required dependency is inactive or conflicting/mutually exclusive options are both active.",
        ],
        "constraints": [
            "Skip constraint enforcement when ctx.resilient_parsing is True (e.g., shell completion).",
            "Eager options such as --help must continue to work even when conflicting or incomplete options are passed.",
            "Do not modify the keys returned by Option.to_info_dict() or Command.to_info_dict().",
        ],
        "edge_cases": [
            "Options populated from ENVIRONMENT or DEFAULT_MAP count as active; DEFAULT values do not.",
            "Paired boolean flags (--flag/--no-flag) set to False are not treated as active.",
            "Symmetric conflicts declared on only one side must still trigger UsageError.",
        ],
        "compatibility": [
            "All existing Click Option, Command, and Group behaviors without constraints remain unchanged.",
        ],
        "examples": [
            "```python",
            "@click.command()",
            "@click.option('--ssl-cert')",
            "@click.option('--ssl-key', requires='ssl_cert')",
            "@click.option('--json-out', 'json_out', is_flag=True, conflicts_with='yaml_out')",
            "@click.option('--yaml-out', 'yaml_out', is_flag=True)",
            "def cli(ssl_cert, ssl_key, json_out, yaml_out): ...",
            "```",
        ],
    },
    "command-lifecycle-hooks": {
        "problem_context": (
            "Click offers Group.result_callback (which runs only after Group subcommands) and "
            "Context.call_on_close (cleanup without execution metadata). Add structured "
            "before_invoke, after_invoke, and on_error lifecycle hooks with LifecycleEvent "
            "payloads for both Command and Group invocations."
        ),
        "expected_behavior": [
            "Provide click.LifecycleEvent carrying phase, command, ctx, params, result, error, and duration_ms.",
            "Provide Command.add_lifecycle_hook(phase, callback) plus @cmd.before_invoke(), @cmd.after_invoke(), and @cmd.on_error() decorators.",
            "Provide Context.add_lifecycle_hook(phase, callback, propagate=False) so parent contexts can observe child command invocations when propagate=True.",
            "Hooks execute deterministically in registration order during Command.invoke.",
        ],
        "api_cli_contract": [
            "click.LifecycleEvent(phase, command, ctx, params, result=None, error=None, duration_ms=None)",
            "Command.add_lifecycle_hook(phase: Literal['before_invoke', 'after_invoke', 'on_error'], callback)",
            "Command.before_invoke() / Command.after_invoke() / Command.on_error()",
            "Context.add_lifecycle_hook(phase, callback, propagate: bool = False)",
        ],
        "requirements": [
            "Reject unsupported lifecycle phase names with ValueError.",
            "Invoke 'before_invoke' hooks before self.callback executes.",
            "Invoke 'after_invoke' hooks with the callback return value and elapsed duration_ms >= 0.0.",
            "Invoke 'on_error' hooks with the raised BaseException and duration_ms, then re-raise the original exception.",
        ],
        "constraints": [
            "Preserve existing Group.result_callback and Context.call_on_close behavior.",
            "Keep 'import click' lightweight without adding disallowed eager top-level stdlib imports.",
        ],
        "edge_cases": [
            "Propagated hooks registered on a parent Group context must fire for invoked subcommands.",
            "Non-propagated context hooks fire only for the context they are registered on.",
            "Commands with callback=None still fire before_invoke and after_invoke cleanly.",
        ],
        "compatibility": [
            "Commands without lifecycle hooks behave identically to baseline.",
        ],
        "examples": [
            "```python",
            "events = []",
            "@click.command()",
            "def ping(): return 'pong'",
            "@ping.after_invoke()",
            "def record(event): events.append((event.phase, event.result))",
            "```",
        ],
    },
    "context-config-profiles": {
        "problem_context": (
            "Click's Context.default_map accepts a single default mapping, leaving applications "
            "to manually implement named environment profiles (e.g., dev, staging, prod), "
            "profile inheritance, cycle checks, and runtime profile resolution."
        ),
        "expected_behavior": [
            "Context accepts optional 'profiles' (mapping of profile name to default mapping) and 'active_profile' (name of active profile).",
            "Context.resolve_profile(name) resolves 'extends' inheritance (string or sequence of parent profile names) via recursive deep merge and strips the 'extends' metadata key.",
            "Context.apply_profile(name, overlay_default_map=True) applies the resolved profile to self.default_map and updates self.active_profile.",
            "Nested subcommand contexts inherit parent.profiles automatically.",
        ],
        "api_cli_contract": [
            "click.Context(..., profiles: Mapping[str, Mapping[str, Any]] | None = None, active_profile: str | None = None)",
            "Context.resolve_profile(profile_name: str) -> dict[str, Any]",
            "Context.apply_profile(profile_name: str, *, overlay_default_map: bool = True) -> dict[str, Any]",
        ],
        "requirements": [
            "Deep-merge nested dictionaries across inheritance chains so child profiles override parent keys without wiping sibling nested keys.",
            "Support both single parent ('extends': 'base') and ordered multi-parent ('extends': ['base', 'eu']) inheritance.",
            "Raise ValueError when resolving an unknown profile or a cyclic 'extends' chain.",
            "Preserve Click's ParameterSource precedence: CLI > envvar > profile/default_map > param default.",
        ],
        "constraints": [
            "Do not mutate the caller's input 'profiles' or 'default_map' dictionaries.",
            "Support forwarding 'profiles' and 'active_profile' via Command context_settings.",
        ],
        "edge_cases": [
            "When overlay_default_map=True and an explicit default_map is provided alongside active_profile, explicit default_map keys take precedence over profile keys.",
            "Subcommands receive their sub-mapping from the resolved parent default_map automatically.",
        ],
        "compatibility": [
            "Existing Context(default_map=...) behavior without profiles is unchanged.",
        ],
        "examples": [
            "```python",
            "profiles = {",
            "    'base': {'serve': {'host': '127.0.0.1', 'port': 8000}},",
            "    'prod': {'extends': 'base', 'serve': {'port': 443}},",
            "}",
            "@click.group(context_settings={'profiles': profiles, 'active_profile': 'prod'})",
            "def cli(): pass",
            "```",
        ],
    },
    "layered-config-loader": {
        "problem_context": (
            "Click provides get_app_dir() and Context.default_map, but includes no built-in "
            "loader to read and deterministically merge layered TOML/JSON configuration files "
            "(such as system -> user -> project -> explicit override) with provenance metadata."
        ),
        "expected_behavior": [
            "Provide click.load_layered_config(paths, *, missing_ok=True, list_strategy='replace', section=None) returning LayeredConfigResult.",
            "Load .toml (via stdlib tomllib) and .json files in precedence order from first (lowest) to last (highest).",
            "Deep-merge nested dictionaries while recording dotted key provenance in LayeredConfigResult.origins.",
            "Raise click.FileError for missing files when missing_ok=False, malformed syntax, unsupported formats, or non-mapping roots.",
        ],
        "api_cli_contract": [
            "click.load_layered_config(paths, *, missing_ok: bool = True, list_strategy: Literal['replace', 'append'] = 'replace', section: str | None = None) -> LayeredConfigResult",
            "click.LayeredConfigResult(values: dict[str, Any], loaded_files: tuple[Path, ...], skipped_files: tuple[Path, ...], origins: dict[str, Path])",
            "Also importable from click.config_layers.",
        ],
        "requirements": [
            "Support list_strategy='replace' (default) and list_strategy='append' (concatenating parent + child lists).",
            "Support optional dotted 'section' extraction (e.g., 'tool.myapp' in pyproject.toml), ignoring a file's section gracefully if absent.",
            "Track loaded_files and skipped_files accurately as tuples of pathlib.Path.",
            "Expose load_layered_config and LayeredConfigResult lazily via click.__getattr__ so 'import click' adds no new eager stdlib imports.",
        ],
        "constraints": [
            "Use Python stdlib tomllib and json only; introduce no external dependencies.",
            "Do not mutate previously loaded layer dictionaries when merging.",
        ],
        "edge_cases": [
            "Empty sequence of paths returns empty values, empty tuples, and empty origins.",
            "A scalar overriding a dict (or dict overriding a scalar) replaces cleanly and updates origins.",
        ],
        "compatibility": [
            "The returned LayeredConfigResult.values dictionary works directly as Context.default_map.",
        ],
        "examples": [
            "```python",
            "cfg = click.load_layered_config([system_toml, user_toml, project_json])",
            "cli(default_map=cfg.values)",
            "```",
        ],
    },
}


def build_task_spec(candidate: FeatureCandidate) -> TaskSpec:
    """Create a complete, non-leaky agent specification for an accepted candidate."""
    details = _SPEC_DETAILS[candidate.task_id]

    def _str_list(key: str) -> list[str]:
        val = details[key]
        assert isinstance(val, list)
        return [str(item) for item in val]

    return TaskSpec(
        task_id=candidate.task_id,
        title=candidate.title,
        problem_context=str(details["problem_context"]),
        expected_behavior=_str_list("expected_behavior"),
        api_cli_contract=_str_list("api_cli_contract"),
        requirements=_str_list("requirements"),
        constraints=_str_list("constraints"),
        edge_cases=_str_list("edge_cases"),
        compatibility=_str_list("compatibility"),
        non_goals=candidate.non_goals,
        acceptance_criteria=candidate.acceptance_criteria,
        examples=_str_list("examples"),
    )
