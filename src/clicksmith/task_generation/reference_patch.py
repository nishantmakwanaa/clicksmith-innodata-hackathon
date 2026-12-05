"""Reference implementation patch generator against the pinned Click baseline."""

from __future__ import annotations

import difflib
import hashlib
from dataclasses import dataclass
from pathlib import Path

from clicksmith.errors import PatchApplicationError
from clicksmith.models import FeatureCandidate


@dataclass(frozen=True)
class ReferencePatchBundle:
    """Generated unified diff patch plus meaningful mutation target."""

    patch_text: str
    patch_sha256: str
    mutation_target_file: str
    mutation_description: str
    mutation_find: str
    mutation_replace: str


def _make_unified_diff(rel_path: str, old_text: str | None, new_text: str) -> str:
    if old_text is None:
        old_lines: list[str] = []
        fromfile = "/dev/null"
    else:
        old_lines = old_text.splitlines(keepends=True)
        fromfile = f"a/{rel_path}"
    new_lines = new_text.splitlines(keepends=True)
    tofile = f"b/{rel_path}"
    diff_lines = list(
        difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=fromfile,
            tofile=tofile,
            n=3,
        )
    )
    if not diff_lines:
        raise PatchApplicationError(f"Generated empty diff for {rel_path}")
    header = f"diff --git a/{rel_path} b/{rel_path}\n"
    if old_text is None:
        header += "new file mode 100644\n"
    return header + "".join(diff_lines)


def _replace_once(source: str, target: str, replacement: str, label: str) -> str:
    if target not in source:
        raise PatchApplicationError(
            f"Anchor not found in pinned baseline for {label!r}: {target[:80]!r}"
        )
    if source.count(target) != 1:
        raise PatchApplicationError(
            f"Anchor is ambiguous ({source.count(target)} hits) for {label!r}"
        )
    return source.replace(target, replacement, 1)


def _build_option_constraints_patch(repo_dir: Path) -> ReferencePatchBundle:
    rel_path = "src/click/core.py"
    src = (repo_dir / rel_path).read_text(encoding="utf-8")
    updated = src

    updated = _replace_once(
        updated,
        "    no_args_is_help: bool\n    hidden: bool\n    deprecated: bool | str\n",
        (
            "    no_args_is_help: bool\n"
            "    hidden: bool\n"
            "    deprecated: bool | str\n"
            "    mutually_exclusive_groups: tuple[tuple[str, ...], ...]\n"
        ),
        "Command annotations",
    )

    updated = _replace_once(
        updated,
        "        hidden: bool = False,\n        deprecated: bool | str = False,\n    ) -> None:",
        (
            "        hidden: bool = False,\n"
            "        deprecated: bool | str = False,\n"
            "        mutually_exclusive_groups: cabc.Sequence[cabc.Sequence[str]] | None = None,\n"
            "    ) -> None:"
        ),
        "Command.__init__ sig",
    )

    updated = _replace_once(
        updated,
        "        self.hidden = hidden\n        self.deprecated = deprecated\n",
        (
            "        self.hidden = hidden\n"
            "        self.deprecated = deprecated\n"
            "        self.mutually_exclusive_groups = tuple(\n"
            "            tuple(group) for group in (mutually_exclusive_groups or ())\n"
            "        )\n"
        ),
        "Command.__init__ body",
    )

    updated = _replace_once(
        updated,
        "        ctx.args = args\n        ctx._opt_prefixes.update(parser._opt_prefixes)\n        return args",
        (
            "        if not ctx.resilient_parsing:\n"
            "            self._validate_parameter_constraints(ctx)\n"
            "\n"
            "        ctx.args = args\n"
            "        ctx._opt_prefixes.update(parser._opt_prefixes)\n"
            "        return args\n"
            "\n"
            "    def _validate_parameter_constraints(self, ctx: Context) -> None:\n"
            "        params_by_name: dict[str, Parameter] = {\n"
            "            p.name: p for p in self.get_params(ctx) if p.name is not None\n"
            "        }\n"
            "\n"
            "        def _is_active(param_name: str) -> bool:\n"
            "            param = params_by_name.get(param_name)\n"
            "            if param is None:\n"
            "                return False\n"
            "            source = ctx.get_parameter_source(param_name)\n"
            "            if source is None or source == ParameterSource.DEFAULT:\n"
            "                return False\n"
            "            value = ctx.params.get(param_name)\n"
            "            if isinstance(param, Option) and param.is_bool_flag:\n"
            "                return bool(value)\n"
            "            return value is not None\n"
            "\n"
            "        for param in self.get_params(ctx):\n"
            "            if not isinstance(param, Option) or param.name is None:\n"
            "                continue\n"
            "            for target in (*param.requires, *param.conflicts_with):\n"
            "                if target not in params_by_name:\n"
            "                    ctx.fail(\n"
            "                        f\"Option '{param.name}' references unknown parameter '{target}'.\"\n"
            "                    )\n"
            "            if not _is_active(param.name):\n"
            "                continue\n"
            "            for req in param.requires:\n"
            "                if not _is_active(req):\n"
            "                    ctx.fail(f\"Option '{param.name}' requires '{req}'.\")\n"
            "            for conflict in param.conflicts_with:\n"
            "                if _is_active(conflict):\n"
            "                    ctx.fail(\n"
            "                        f\"Option '{param.name}' cannot be used together with '{conflict}'.\"\n"
            "                    )\n"
            "\n"
            "        for group in self.mutually_exclusive_groups:\n"
            "            for member in group:\n"
            "                if member not in params_by_name:\n"
            "                    ctx.fail(\n"
            "                        f\"Mutually exclusive group references unknown parameter '{member}'.\"\n"
            "                    )\n"
            "            active = [name for name in group if _is_active(name)]\n"
            "            if len(active) > 1:\n"
            "                joined = \", \".join(repr(n) for n in active)\n"
            "                ctx.fail(f\"Options {joined} are mutually exclusive.\")"
        ),
        "Command.parse_args constraints",
    )

    updated = _replace_once(
        updated,
        "    show_choices: bool\n    show_envvar: bool\n",
        (
            "    show_choices: bool\n"
            "    show_envvar: bool\n"
            "    requires: tuple[str, ...]\n"
            "    conflicts_with: tuple[str, ...]\n"
        ),
        "Option annotations",
    )

    updated = _replace_once(
        updated,
        "        show_envvar: bool = False,\n        deprecated: bool | str = False,\n        **attrs: t.Any,\n    ) -> None:",
        (
            "        show_envvar: bool = False,\n"
            "        deprecated: bool | str = False,\n"
            "        requires: str | cabc.Sequence[str] | None = None,\n"
            "        conflicts_with: str | cabc.Sequence[str] | None = None,\n"
            "        **attrs: t.Any,\n"
            "    ) -> None:"
        ),
        "Option.__init__ sig",
    )

    updated = _replace_once(
        updated,
        "        self.show_envvar = show_envvar\n\n        # Phase 5: validate. Raises on illegal kwarg combinations.",
        (
            "        self.show_envvar = show_envvar\n"
            "        self.requires = self._normalize_constraint_names(requires, 'requires')\n"
            "        self.conflicts_with = self._normalize_constraint_names(\n"
            "            conflicts_with, 'conflicts_with'\n"
            "        )\n\n"
            "        # Phase 5: validate. Raises on illegal kwarg combinations."
        ),
        "Option.__init__ body",
    )

    updated = _replace_once(
        updated,
        "        # Phase 5: validate. Raises on illegal kwarg combinations.\n        self._validate(prompt, deprecated)",
        (
            "        # Phase 5: validate. Raises on illegal kwarg combinations.\n"
            "        self._validate(prompt, deprecated)\n"
            "        if self.name is not None and (\n"
            "            self.name in self.requires or self.name in self.conflicts_with\n"
            "        ):\n"
            "            raise ValueError(\n"
            "                f\"Option '{self.name}' cannot declare a constraint on itself.\"\n"
            "            )\n"
            "\n"
            "    @staticmethod\n"
            "    def _normalize_constraint_names(\n"
            "        names: str | cabc.Sequence[str] | None, field_name: str\n"
            "    ) -> tuple[str, ...]:\n"
            "        if names is None:\n"
            "            return ()\n"
            "        items = (names,) if isinstance(names, str) else tuple(names)\n"
            "        cleaned: list[str] = []\n"
            "        for item in items:\n"
            "            if not isinstance(item, str) or not item.strip():\n"
            "                raise ValueError(\n"
            "                    f\"'{field_name}' entries must be non-empty parameter names.\"\n"
            "                )\n"
            "            cleaned.append(item.strip())\n"
            "        return tuple(cleaned)"
        ),
        "Option._normalize_constraint_names",
    )

    patch = _make_unified_diff(rel_path, src, updated)
    return ReferencePatchBundle(
        patch_text=patch,
        patch_sha256=hashlib.sha256(patch.encode("utf-8")).hexdigest(),
        mutation_target_file=rel_path,
        mutation_description="Disable Command._validate_parameter_constraints invocation during parse_args",
        mutation_find="        if not ctx.resilient_parsing:\n            self._validate_parameter_constraints(ctx)",
        mutation_replace="        if False and not ctx.resilient_parsing:\n            self._validate_parameter_constraints(ctx)",
    )


def _build_lifecycle_hooks_patch(repo_dir: Path) -> ReferencePatchBundle:
    core_rel = "src/click/core.py"
    init_rel = "src/click/__init__.py"
    core_src = (repo_dir / core_rel).read_text(encoding="utf-8")
    init_src = (repo_dir / init_rel).read_text(encoding="utf-8")

    core_upd = core_src
    core_upd = _replace_once(
        core_upd,
        "class Context:\n",
        (
            "class LifecycleEvent:\n"
            '    """Structured event payload delivered to command lifecycle hooks."""\n\n'
            "    __slots__ = (\n"
            '        "phase",\n'
            '        "command",\n'
            '        "ctx",\n'
            '        "params",\n'
            '        "result",\n'
            '        "error",\n'
            '        "duration_ms",\n'
            "    )\n\n"
            "    def __init__(\n"
            "        self,\n"
            '        phase: t.Literal["before_invoke", "after_invoke", "on_error"],\n'
            "        command: Command,\n"
            "        ctx: Context,\n"
            "        params: dict[str, t.Any],\n"
            "        result: t.Any = None,\n"
            "        error: BaseException | None = None,\n"
            "        duration_ms: float | None = None,\n"
            "    ) -> None:\n"
            "        self.phase = phase\n"
            "        self.command = command\n"
            "        self.ctx = ctx\n"
            "        self.params = params\n"
            "        self.result = result\n"
            "        self.error = error\n"
            "        self.duration_ms = duration_ms\n\n"
            "    def __repr__(self) -> str:\n"
            "        return (\n"
            '            f"<LifecycleEvent phase={self.phase!r} "\n'
            '            f"command={self.command.name!r} duration_ms={self.duration_ms!r}>"\n'
            "        )\n\n\n"
            "class Context:\n"
        ),
        "LifecycleEvent class",
    )

    core_upd = _replace_once(
        core_upd,
        "    _close_callbacks: list[t.Callable[[], t.Any]]\n    _depth: int\n",
        (
            "    _close_callbacks: list[t.Callable[[], t.Any]]\n"
            "    _lifecycle_hooks: list[tuple[str, t.Callable[[LifecycleEvent], t.Any], bool]]\n"
            "    _depth: int\n"
        ),
        "Context lifecycle annotations",
    )

    core_upd = _replace_once(
        core_upd,
        "        self._close_callbacks = []\n",
        (
            "        self._close_callbacks = []\n"
            "        self._lifecycle_hooks = [\n"
            "            (phase, cb, True)\n"
            "            for phase, cb, prop in getattr(parent, '_lifecycle_hooks', [])\n"
            "            if prop\n"
            "        ]\n"
        ),
        "Context lifecycle init",
    )

    core_upd = _replace_once(
        core_upd,
        "    def call_on_close(self, f: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]:",
        (
            "    def add_lifecycle_hook(\n"
            "        self,\n"
            '        phase: t.Literal["before_invoke", "after_invoke", "on_error"],\n'
            "        callback: t.Callable[[LifecycleEvent], t.Any],\n"
            "        *,\n"
            "        propagate: bool = False,\n"
            "    ) -> t.Callable[[LifecycleEvent], t.Any]:\n"
            '        if phase not in ("before_invoke", "after_invoke", "on_error"):\n'
            "            raise ValueError(f\"Unsupported lifecycle phase: {phase!r}\")\n"
            "        self._lifecycle_hooks.append((phase, callback, propagate))\n"
            "        return callback\n\n"
            "    def call_on_close(self, f: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]:"
        ),
        "Context.add_lifecycle_hook",
    )

    core_upd = _replace_once(
        core_upd,
        "        self.hidden = hidden\n        self.deprecated = deprecated\n",
        (
            "        self.hidden = hidden\n"
            "        self.deprecated = deprecated\n"
            "        self._lifecycle_hooks: dict[str, list[t.Callable[[LifecycleEvent], t.Any]]] = {\n"
            '            "before_invoke": [],\n'
            '            "after_invoke": [],\n'
            '            "on_error": [],\n'
            "        }\n"
        ),
        "Command lifecycle init",
    )

    core_upd = _replace_once(
        core_upd,
        "    def invoke(self, ctx: Context) -> t.Any:\n"
        '        """Given a context, this invokes the attached callback (if it exists)\n'
        '        in the right way.\n'
        '        """\n'
        "        if self.deprecated:\n"
        "            message = _(\n"
        '                "DeprecationWarning: The command {name!r} is deprecated.{extra_message}"\n'
        "            ).format(\n"
        "                name=self.name,\n"
        "                extra_message=_format_deprecated_suffix(self.deprecated),\n"
        "            )\n"
        '            echo(style(message, fg="red"), err=True)\n\n'
        "        if self.callback is not None:\n"
        "            return ctx.invoke(self.callback, **ctx.params)",
        (
            "    def add_lifecycle_hook(\n"
            "        self,\n"
            '        phase: t.Literal["before_invoke", "after_invoke", "on_error"],\n'
            "        callback: t.Callable[[LifecycleEvent], t.Any],\n"
            "    ) -> t.Callable[[LifecycleEvent], t.Any]:\n"
            "        if phase not in self._lifecycle_hooks:\n"
            "            raise ValueError(f\"Unsupported lifecycle phase: {phase!r}\")\n"
            "        self._lifecycle_hooks[phase].append(callback)\n"
            "        return callback\n\n"
            "    def before_invoke(\n"
            "        self,\n"
            "    ) -> t.Callable[[t.Callable[[LifecycleEvent], t.Any]], t.Callable[[LifecycleEvent], t.Any]]:\n"
            "        def decorator(func: t.Callable[[LifecycleEvent], t.Any]) -> t.Callable[[LifecycleEvent], t.Any]:\n"
            '            return self.add_lifecycle_hook("before_invoke", func)\n'
            "        return decorator\n\n"
            "    def after_invoke(\n"
            "        self,\n"
            "    ) -> t.Callable[[t.Callable[[LifecycleEvent], t.Any]], t.Callable[[LifecycleEvent], t.Any]]:\n"
            "        def decorator(func: t.Callable[[LifecycleEvent], t.Any]) -> t.Callable[[LifecycleEvent], t.Any]:\n"
            '            return self.add_lifecycle_hook("after_invoke", func)\n'
            "        return decorator\n\n"
            "    def on_error(\n"
            "        self,\n"
            "    ) -> t.Callable[[t.Callable[[LifecycleEvent], t.Any]], t.Callable[[LifecycleEvent], t.Any]]:\n"
            "        def decorator(func: t.Callable[[LifecycleEvent], t.Any]) -> t.Callable[[LifecycleEvent], t.Any]:\n"
            '            return self.add_lifecycle_hook("on_error", func)\n'
            "        return decorator\n\n"
            "    def _emit_lifecycle_event(\n"
            "        self,\n"
            '        phase: t.Literal["before_invoke", "after_invoke", "on_error"],\n'
            "        ctx: Context,\n"
            "        *,\n"
            "        result: t.Any = None,\n"
            "        error: BaseException | None = None,\n"
            "        duration_ms: float | None = None,\n"
            "    ) -> None:\n"
            "        hooks = list(self._lifecycle_hooks.get(phase, ()))\n"
            "        hooks.extend(\n"
            "            cb for hook_phase, cb, _ in getattr(ctx, '_lifecycle_hooks', ())\n"
            "            if hook_phase == phase\n"
            "        )\n"
            "        if not hooks:\n"
            "            return\n"
            "        event = LifecycleEvent(\n"
            "            phase=phase,\n"
            "            command=self,\n"
            "            ctx=ctx,\n"
            "            params=dict(ctx.params),\n"
            "            result=result,\n"
            "            error=error,\n"
            "            duration_ms=duration_ms,\n"
            "        )\n"
            "        for hook in hooks:\n"
            "            hook(event)\n\n"
            "    def invoke(self, ctx: Context) -> t.Any:\n"
            '        """Given a context, this invokes the attached callback (if it exists)\n'
            '        in the right way.\n'
            '        """\n'
            "        if self.deprecated:\n"
            "            message = _(\n"
            '                "DeprecationWarning: The command {name!r} is deprecated.{extra_message}"\n'
            "            ).format(\n"
            "                name=self.name,\n"
            "                extra_message=_format_deprecated_suffix(self.deprecated),\n"
            "            )\n"
            '            echo(style(message, fg="red"), err=True)\n\n'
            "        has_hooks = bool(\n"
            "            any(self._lifecycle_hooks.values()) or getattr(ctx, '_lifecycle_hooks', ())\n"
            "        )\n"
            "        if not has_hooks:\n"
            "            if self.callback is not None:\n"
            "                return ctx.invoke(self.callback, **ctx.params)\n"
            "            return None\n\n"
            "        import time\n"
            "        start = time.perf_counter()\n"
            '        self._emit_lifecycle_event("before_invoke", ctx)\n'
            "        try:\n"
            "            rv = (\n"
            "                ctx.invoke(self.callback, **ctx.params)\n"
            "                if self.callback is not None\n"
            "                else None\n"
            "            )\n"
            "        except BaseException as exc:\n"
            "            elapsed = (time.perf_counter() - start) * 1000.0\n"
            '            self._emit_lifecycle_event("on_error", ctx, error=exc, duration_ms=elapsed)\n'
            "            raise\n"
            "        elapsed = (time.perf_counter() - start) * 1000.0\n"
            '        self._emit_lifecycle_event("after_invoke", ctx, result=rv, duration_ms=elapsed)\n'
            "        return rv"
        ),
        "Command.invoke lifecycle",
    )

    init_upd = _replace_once(
        init_src,
        "from .core import Group as Group\n",
        "from .core import Group as Group\nfrom .core import LifecycleEvent as LifecycleEvent\n",
        "click.__init__ LifecycleEvent",
    )

    patch = _make_unified_diff(core_rel, core_src, core_upd) + _make_unified_diff(
        init_rel, init_src, init_upd
    )
    return ReferencePatchBundle(
        patch_text=patch,
        patch_sha256=hashlib.sha256(patch.encode("utf-8")).hexdigest(),
        mutation_target_file=core_rel,
        mutation_description="Suppress after_invoke lifecycle emission in Command.invoke",
        mutation_find='        self._emit_lifecycle_event("after_invoke", ctx, result=rv, duration_ms=elapsed)',
        mutation_replace='        pass  # mutated: skipped after_invoke emission',
    )


def _build_context_profiles_patch(repo_dir: Path) -> ReferencePatchBundle:
    rel_path = "src/click/core.py"
    src = (repo_dir / rel_path).read_text(encoding="utf-8")
    upd = src

    upd = _replace_once(
        upd,
        "    default_map: cabc.MutableMapping[str, t.Any] | None\n",
        (
            "    default_map: cabc.MutableMapping[str, t.Any] | None\n"
            "    profiles: dict[str, dict[str, t.Any]]\n"
            "    active_profile: str | None\n"
        ),
        "Context profile annotations",
    )

    upd = _replace_once(
        upd,
        "        color: bool | None = None,\n        show_default: bool | None = None,\n    ) -> None:",
        (
            "        color: bool | None = None,\n"
            "        show_default: bool | None = None,\n"
            "        profiles: cabc.Mapping[str, cabc.Mapping[str, t.Any]] | None = None,\n"
            "        active_profile: str | None = None,\n"
            "    ) -> None:"
        ),
        "Context.__init__ profile sig",
    )

    upd = _replace_once(
        upd,
        "        self.default_map = default_map\n",
        (
            "        if profiles is None and parent is not None:\n"
            "            self.profiles = {k: dict(v) for k, v in parent.profiles.items()}\n"
            "        else:\n"
            "            self.profiles = {k: dict(v) for k, v in (profiles or {}).items()}\n"
            "        self.active_profile = active_profile\n"
            "        self.default_map = dict(default_map) if default_map is not None else None\n"
            "        if active_profile is not None:\n"
            "            self.apply_profile(active_profile, overlay_default_map=True)\n"
        ),
        "Context.__init__ profile body",
    )

    upd = _replace_once(
        upd,
        "    def _default_map_has(self, name: str | None) -> bool:",
        (
            "    @staticmethod\n"
            "    def _deep_merge_dicts(\n"
            "        base: cabc.Mapping[str, t.Any],\n"
            "        override: cabc.Mapping[str, t.Any],\n"
            "    ) -> dict[str, t.Any]:\n"
            "        merged: dict[str, t.Any] = {\n"
            "            k: (dict(v) if isinstance(v, cabc.Mapping) else v)\n"
            "            for k, v in base.items()\n"
            "        }\n"
            "        for key, value in override.items():\n"
            "            if isinstance(value, cabc.Mapping) and isinstance(\n"
            "                merged.get(key), cabc.Mapping\n"
            "            ):\n"
            "                merged[key] = Context._deep_merge_dicts(merged[key], value)\n"
            "            elif isinstance(value, cabc.Mapping):\n"
            "                merged[key] = Context._deep_merge_dicts({}, value)\n"
            "            else:\n"
            "                merged[key] = value\n"
            "        return merged\n\n"
            "    def resolve_profile(\n"
            "        self,\n"
            "        profile_name: str,\n"
            "        _seen: tuple[str, ...] = (),\n"
            "    ) -> dict[str, t.Any]:\n"
            "        if profile_name in _seen:\n"
            '            cycle = " -> ".join([*_seen, profile_name])\n'
            '            raise ValueError(f"Cyclic profile inheritance detected: {cycle}")\n'
            "        if profile_name not in self.profiles:\n"
            '            raise ValueError(f"Unknown configuration profile: {profile_name!r}")\n'
            "        raw = dict(self.profiles[profile_name])\n"
            '        extends = raw.pop("extends", None)\n'
            "        resolved: dict[str, t.Any] = {}\n"
            "        if extends is not None:\n"
            "            parents = [extends] if isinstance(extends, str) else list(extends)\n"
            "            for parent_name in parents:\n"
            "                parent_resolved = self.resolve_profile(\n"
            "                    parent_name, _seen=(*_seen, profile_name)\n"
            "                )\n"
            "                resolved = self._deep_merge_dicts(resolved, parent_resolved)\n"
            "        return self._deep_merge_dicts(resolved, raw)\n\n"
            "    def apply_profile(\n"
            "        self,\n"
            "        profile_name: str,\n"
            "        *,\n"
            "        overlay_default_map: bool = True,\n"
            "    ) -> dict[str, t.Any]:\n"
            "        resolved = self.resolve_profile(profile_name)\n"
            "        if overlay_default_map and self.default_map is not None:\n"
            "            final_map = self._deep_merge_dicts(resolved, self.default_map)\n"
            "        else:\n"
            "            final_map = resolved\n"
            "        self.default_map = final_map\n"
            "        self.active_profile = profile_name\n"
            "        return final_map\n\n"
            "    def _default_map_has(self, name: str | None) -> bool:"
        ),
        "Context.resolve_profile and apply_profile",
    )

    patch = _make_unified_diff(rel_path, src, upd)
    return ReferencePatchBundle(
        patch_text=patch,
        patch_sha256=hashlib.sha256(patch.encode("utf-8")).hexdigest(),
        mutation_target_file=rel_path,
        mutation_description="Invert profile inheritance merge precedence so parent overwrites child",
        mutation_find="        return self._deep_merge_dicts(resolved, raw)",
        mutation_replace="        return self._deep_merge_dicts(raw, resolved)",
    )


def _build_layered_config_patch(repo_dir: Path) -> ReferencePatchBundle:
    new_rel = "src/click/config_layers.py"
    init_rel = "src/click/__init__.py"
    init_src = (repo_dir / init_rel).read_text(encoding="utf-8")

    config_layers_code = '''"""Deterministic layered TOML/JSON configuration loading for Click."""

from __future__ import annotations

import collections.abc as cabc
import json
import os
import tomllib
import typing as t
from dataclasses import dataclass
from pathlib import Path

from .exceptions import FileError


@dataclass(frozen=True)
class LayeredConfigResult:
    """Merged configuration values and provenance metadata."""

    values: dict[str, t.Any]
    loaded_files: tuple[Path, ...]
    skipped_files: tuple[Path, ...]
    origins: dict[str, Path]


def _extract_section(
    data: dict[str, t.Any], section: str | None, file_path: Path
) -> dict[str, t.Any]:
    if not section:
        return data
    current: t.Any = data
    for part in section.split("."):
        if not isinstance(current, cabc.Mapping):
            raise FileError(
                str(file_path),
                hint=f"Expected mapping while traversing section {section!r}.",
            )
        if part not in current:
            return {}
        current = current[part]
    if not isinstance(current, cabc.Mapping):
        raise FileError(
            str(file_path),
            hint=f"Section {section!r} must be a mapping/table.",
        )
    return dict(current)


def _merge_layer(
    target: dict[str, t.Any],
    layer: cabc.Mapping[str, t.Any],
    *,
    source_path: Path,
    origins: dict[str, Path],
    list_strategy: t.Literal["replace", "append"],
    prefix: str = "",
) -> dict[str, t.Any]:
    result = dict(target)
    for key, value in layer.items():
        dotted = f"{prefix}.{key}" if prefix else key
        existing = result.get(key)
        if isinstance(value, cabc.Mapping) and isinstance(existing, cabc.Mapping):
            result[key] = _merge_layer(
                dict(existing),
                value,
                source_path=source_path,
                origins=origins,
                list_strategy=list_strategy,
                prefix=dotted,
            )
        elif isinstance(value, cabc.Mapping):
            result[key] = _merge_layer(
                {},
                value,
                source_path=source_path,
                origins=origins,
                list_strategy=list_strategy,
                prefix=dotted,
            )
        elif (
            list_strategy == "append"
            and isinstance(value, list)
            and isinstance(existing, list)
        ):
            result[key] = [*existing, *value]
            origins[dotted] = source_path
        else:
            result[key] = list(value) if isinstance(value, list) else value
            origins[dotted] = source_path
    return result


def load_layered_config(
    paths: cabc.Sequence[str | os.PathLike[str]],
    *,
    missing_ok: bool = True,
    list_strategy: t.Literal["replace", "append"] = "replace",
    section: str | None = None,
) -> LayeredConfigResult:
    """Load and deterministically merge TOML/JSON config files (low -> high precedence)."""
    if list_strategy not in ("replace", "append"):
        raise ValueError(f"Unsupported list_strategy: {list_strategy!r}")

    merged: dict[str, t.Any] = {}
    loaded: list[Path] = []
    skipped: list[Path] = []
    origins: dict[str, Path] = {}

    for raw_path in paths:
        path = Path(raw_path)
        if not path.exists():
            if missing_ok:
                skipped.append(path)
                continue
            raise FileError(str(path), hint="Configuration file does not exist.")

        suffix = path.suffix.lower()
        try:
            text = path.read_text(encoding="utf-8")
            if suffix == ".toml":
                parsed = tomllib.loads(text)
            elif suffix == ".json":
                parsed = json.loads(text)
            else:
                raise FileError(
                    str(path),
                    hint=f"Unsupported config extension {suffix!r}; expected .toml or .json.",
                )
        except (OSError, tomllib.TOMLDecodeError, json.JSONDecodeError) as exc:
            raise FileError(str(path), hint=str(exc)) from exc

        if not isinstance(parsed, cabc.Mapping):
            raise FileError(str(path), hint="Top-level config must be a mapping/table.")

        layer_data = _extract_section(dict(parsed), section, path)
        merged = _merge_layer(
            merged,
            layer_data,
            source_path=path,
            origins=origins,
            list_strategy=list_strategy,
        )
        loaded.append(path)

    return LayeredConfigResult(
        values=merged,
        loaded_files=tuple(loaded),
        skipped_files=tuple(skipped),
        origins=origins,
    )
'''

    init_upd = _replace_once(
        init_src,
        "    raise AttributeError(name)",
        (
            '    if name in ("load_layered_config", "LayeredConfigResult"):\n'
            "        from . import config_layers\n\n"
            "        return getattr(config_layers, name)\n\n"
            "    raise AttributeError(name)"
        ),
        "click.__init__ lazy config_layers export",
    )

    patch = _make_unified_diff(new_rel, None, config_layers_code) + _make_unified_diff(
        init_rel, init_src, init_upd
    )
    return ReferencePatchBundle(
        patch_text=patch,
        patch_sha256=hashlib.sha256(patch.encode("utf-8")).hexdigest(),
        mutation_target_file=new_rel,
        mutation_description="Shallow-overwrite nested dicts instead of recursive deep merge in _merge_layer",
        mutation_find="        if isinstance(value, cabc.Mapping) and isinstance(existing, cabc.Mapping):",
        mutation_replace="        if False and isinstance(value, cabc.Mapping) and isinstance(existing, cabc.Mapping):",
    )


def generate_reference_artifacts(
    repo_dir: Path, candidate: FeatureCandidate
) -> ReferencePatchBundle:
    """Build a verified unified diff patch against the pinned baseline checkout."""
    builders = {
        "declarative-option-constraints": _build_option_constraints_patch,
        "command-lifecycle-hooks": _build_lifecycle_hooks_patch,
        "context-config-profiles": _build_context_profiles_patch,
        "layered-config-loader": _build_layered_config_patch,
    }
    builder = builders.get(candidate.task_id)
    if builder is None:
        raise PatchApplicationError(
            f"No reference patch builder registered for task {candidate.task_id!r}."
        )
    return builder(repo_dir)
