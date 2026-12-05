# Named Configuration Profiles with Inheritance on Context

## Problem & Context
Click's Context.default_map accepts a single default mapping, leaving applications to manually implement named environment profiles (e.g., dev, staging, prod), profile inheritance, cycle checks, and runtime profile resolution.

## Expected Behavior
- Context accepts optional 'profiles' (mapping of profile name to default mapping) and 'active_profile' (name of active profile).
- Context.resolve_profile(name) resolves 'extends' inheritance (string or sequence of parent profile names) via recursive deep merge and strips the 'extends' metadata key.
- Context.apply_profile(name, overlay_default_map=True) applies the resolved profile to self.default_map and updates self.active_profile.
- Nested subcommand contexts inherit parent.profiles automatically.

## Public API / CLI Contract
- click.Context(..., profiles: Mapping[str, Mapping[str, Any]] | None = None, active_profile: str | None = None)
- Context.resolve_profile(profile_name: str) -> dict[str, Any]
- Context.apply_profile(profile_name: str, *, overlay_default_map: bool = True) -> dict[str, Any]

## Requirements & Constraints
- Deep-merge nested dictionaries across inheritance chains so child profiles override parent keys without wiping sibling nested keys.
- Support both single parent ('extends': 'base') and ordered multi-parent ('extends': ['base', 'eu']) inheritance.
- Raise ValueError when resolving an unknown profile or a cyclic 'extends' chain.
- Preserve Click's ParameterSource precedence: CLI > envvar > profile/default_map > param default.
- Constraint: Do not mutate the caller's input 'profiles' or 'default_map' dictionaries.
- Constraint: Support forwarding 'profiles' and 'active_profile' via Command context_settings.

## Edge Cases & Compatibility
- When overlay_default_map=True and an explicit default_map is provided alongside active_profile, explicit default_map keys take precedence over profile keys.
- Subcommands receive their sub-mapping from the resolved parent default_map automatically.
- Compatibility: Existing Context(default_map=...) behavior without profiles is unchanged.

## Non-Goals
- Do not read external files automatically inside Context.__init__.
- Do not alter ParameterSource precedence (COMMANDLINE > ENVIRONMENT > DEFAULT_MAP).

## Measurable Acceptance Criteria
- Child profiles inherit and deep-merge nested command defaults from 'extends' parents.
- Unknown profile names and cyclic 'extends' references raise ValueError.
- Explicit CLI arguments and environment variables still override profile defaults.
- Explicit default_map overrides profile values when overlay_default_map=True.

## Examples
```python
profiles = {
    'base': {'serve': {'host': '127.0.0.1', 'port': 8000}},
    'prod': {'extends': 'base', 'serve': {'port': 443}},
}
@click.group(context_settings={'profiles': profiles, 'active_profile': 'prod'})
def cli(): pass
```
