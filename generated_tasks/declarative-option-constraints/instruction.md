# Declarative Option Dependency and Conflict Rules

## Problem & Context
In Click, option relationships such as dependencies (e.g., '--ssl-key' requires '--ssl-cert') and mutual exclusivity (e.g., '--json' conflicts with '--yaml') must currently be coded imperatively inside each command callback. Add first-class declarative constraint rules to Option and Command.

## Expected Behavior
- Option accepts optional 'requires' and 'conflicts_with' parameter names (a single string or sequence of strings).
- Command accepts optional 'mutually_exclusive_groups' (a sequence of parameter-name sequences).
- During Command.parse_args, active parameters are validated against all declared rules and raise click.UsageError on violation.
- Parameters that retain their implicit default value (ParameterSource.DEFAULT) or boolean flags set to False do not count as active.

## Public API / CLI Contract
- click.Option(..., requires: str | Sequence[str] | None = None, conflicts_with: str | Sequence[str] | None = None)
- @click.option(..., requires=..., conflicts_with=...)
- click.Command(..., mutually_exclusive_groups: Sequence[Sequence[str]] | None = None)
- @click.command(..., mutually_exclusive_groups=...)

## Requirements & Constraints
- Normalize string inputs into tuples of parameter names on Option.requires and Option.conflicts_with.
- Validate constraint declarations on Option.__init__ (reject empty names or self-references with ValueError).
- Validate unknown constraint target names during Command.parse_args and raise UsageError.
- Raise click.UsageError (via ctx.fail) when a required dependency is inactive or conflicting/mutually exclusive options are both active.
- Constraint: Skip constraint enforcement when ctx.resilient_parsing is True (e.g., shell completion).
- Constraint: Eager options such as --help must continue to work even when conflicting or incomplete options are passed.
- Constraint: Do not modify the keys returned by Option.to_info_dict() or Command.to_info_dict().

## Edge Cases & Compatibility
- Options populated from ENVIRONMENT or DEFAULT_MAP count as active; DEFAULT values do not.
- Paired boolean flags (--flag/--no-flag) set to False are not treated as active.
- Symmetric conflicts declared on only one side must still trigger UsageError.
- Compatibility: All existing Click Option, Command, and Group behaviors without constraints remain unchanged.

## Non-Goals
- Do not alter Option.to_info_dict() or Command.to_info_dict() output schemas.
- Do not add cross-command constraints between parent Group and child Command.

## Measurable Acceptance Criteria
- Providing an option with an unmet 'requires' target raises UsageError naming both parameters.
- Providing two conflicting or mutually exclusive options raises UsageError.
- Eager --help and resilient_parsing=True bypass constraint failures.
- Existing Click options without constraints behave identically to baseline.

## Examples
```python
@click.command()
@click.option('--ssl-cert')
@click.option('--ssl-key', requires='ssl_cert')
@click.option('--json-out', 'json_out', is_flag=True, conflicts_with='yaml_out')
@click.option('--yaml-out', 'yaml_out', is_flag=True)
def cli(ssl_cert, ssl_key, json_out, yaml_out): ...
```
