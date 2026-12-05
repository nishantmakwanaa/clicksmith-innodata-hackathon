# Deterministic Layered Configuration-File Loader

## Problem & Context
Click provides get_app_dir() and Context.default_map, but includes no built-in loader to read and deterministically merge layered TOML/JSON configuration files (such as system -> user -> project -> explicit override) with provenance metadata.

## Expected Behavior
- Provide click.load_layered_config(paths, *, missing_ok=True, list_strategy='replace', section=None) returning LayeredConfigResult.
- Load .toml (via stdlib tomllib) and .json files in precedence order from first (lowest) to last (highest).
- Deep-merge nested dictionaries while recording dotted key provenance in LayeredConfigResult.origins.
- Raise click.FileError for missing files when missing_ok=False, malformed syntax, unsupported formats, or non-mapping roots.

## Public API / CLI Contract
- click.load_layered_config(paths, *, missing_ok: bool = True, list_strategy: Literal['replace', 'append'] = 'replace', section: str | None = None) -> LayeredConfigResult
- click.LayeredConfigResult(values: dict[str, Any], loaded_files: tuple[Path, ...], skipped_files: tuple[Path, ...], origins: dict[str, Path])
- Also importable from click.config_layers.

## Requirements & Constraints
- Support list_strategy='replace' (default) and list_strategy='append' (concatenating parent + child lists).
- Support optional dotted 'section' extraction (e.g., 'tool.myapp' in pyproject.toml), ignoring a file's section gracefully if absent.
- Track loaded_files and skipped_files accurately as tuples of pathlib.Path.
- Expose load_layered_config and LayeredConfigResult lazily via click.__getattr__ so 'import click' adds no new eager stdlib imports.
- Constraint: Use Python stdlib tomllib and json only; introduce no external dependencies.
- Constraint: Do not mutate previously loaded layer dictionaries when merging.

## Edge Cases & Compatibility
- Empty sequence of paths returns empty values, empty tuples, and empty origins.
- A scalar overriding a dict (or dict overriding a scalar) replaces cleanly and updates origins.
- Compatibility: The returned LayeredConfigResult.values dictionary works directly as Context.default_map.

## Non-Goals
- Do not add third-party YAML/INI dependencies.
- Do not perform eager imports of json/tomllib/pathlib during 'import click'.

## Measurable Acceptance Criteria
- Higher-precedence layers override scalar keys while deep-merging nested dicts.
- origins maps dotted key paths to the final winning Path.
- Malformed files, unsupported extensions, or missing_ok=False missing files raise FileError.
- test_light_imports continues to pass with zero new eager stdlib imports.

## Examples
```python
cfg = click.load_layered_config([system_toml, user_toml, project_json])
cli(default_map=cfg.values)
```
