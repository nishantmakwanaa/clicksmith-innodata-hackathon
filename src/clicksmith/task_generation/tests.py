"""Feature test (fail-to-pass) and regression test (pass-to-pass) generator."""

from __future__ import annotations

from dataclasses import dataclass

from clicksmith.errors import ClickSmithError
from clicksmith.models import FeatureCandidate, TestClassification


@dataclass(frozen=True)
class GeneratedTestBundle:
    """Generated pytest file and explicit fail-to-pass / pass-to-pass classification."""

    relpath: str
    content: str
    classification: TestClassification


_FEATURE_TESTS: dict[str, tuple[str, list[str], list[str], str]] = {
    "declarative-option-constraints": (
        "tests/test_option_constraints.py",
        [
            "test_option_requires_satisfied_and_missing",
            "test_option_conflicts_with_cli_and_env",
            "test_mutually_exclusive_groups_enforced",
            "test_bool_flag_false_does_not_conflict",
            "test_resilient_parsing_and_help_bypass_constraints",
            "test_invalid_constraint_declarations_rejected",
        ],
        [
            "tests/test_options.py",
            "tests/test_basic.py",
            "tests/test_info_dict.py",
        ],
        '''import pytest

import click


def test_option_requires_satisfied_and_missing(runner):
    @click.command()
    @click.option("--ssl-cert")
    @click.option("--ssl-key", requires="ssl_cert")
    def cli(ssl_cert, ssl_key):
        click.echo(f"{ssl_cert}:{ssl_key}")

    bad = runner.invoke(cli, ["--ssl-key", "key.pem"])
    assert bad.exit_code == 2
    assert "requires" in bad.output
    assert "ssl_cert" in bad.output

    good = runner.invoke(cli, ["--ssl-cert", "cert.pem", "--ssl-key", "key.pem"])
    assert good.exit_code == 0
    assert good.output.strip() == "cert.pem:key.pem"


def test_option_conflicts_with_cli_and_env(runner):
    @click.command()
    @click.option("--json-out", is_flag=True, conflicts_with=["yaml_out"])
    @click.option("--yaml-out", is_flag=True, envvar="TEST_YAML_OUT")
    def cli(json_out, yaml_out):
        click.echo(f"json={json_out},yaml={yaml_out}")

    conflict = runner.invoke(cli, ["--json-out", "--yaml-out"])
    assert conflict.exit_code == 2
    assert "cannot be used together" in conflict.output

    env_conflict = runner.invoke(cli, ["--json-out"], env={"TEST_YAML_OUT": "1"})
    assert env_conflict.exit_code == 2
    assert "cannot be used together" in env_conflict.output

    ok = runner.invoke(cli, ["--json-out"])
    assert ok.exit_code == 0


def test_mutually_exclusive_groups_enforced(runner):
    @click.command(mutually_exclusive_groups=[["fast", "accurate", "balanced"]])
    @click.option("--fast", is_flag=True)
    @click.option("--accurate", is_flag=True)
    @click.option("--balanced", is_flag=True)
    def cli(fast, accurate, balanced):
        click.echo("ok")

    res = runner.invoke(cli, ["--fast", "--accurate"])
    assert res.exit_code == 2
    assert "mutually exclusive" in res.output

    single = runner.invoke(cli, ["--balanced"])
    assert single.exit_code == 0


def test_bool_flag_false_does_not_conflict(runner):
    @click.command()
    @click.option("--cache/--no-cache", default=True, conflicts_with="offline")
    @click.option("--offline", is_flag=True)
    def cli(cache, offline):
        click.echo(f"{cache}:{offline}")

    # Default --cache was not explicitly passed, so --offline is allowed.
    res1 = runner.invoke(cli, ["--offline"])
    assert res1.exit_code == 0

    # Explicitly disabling --no-cache sets bool flag False, so --offline is allowed.
    res2 = runner.invoke(cli, ["--no-cache", "--offline"])
    assert res2.exit_code == 0

    # Explicitly enabling --cache conflicts with --offline.
    res3 = runner.invoke(cli, ["--cache", "--offline"])
    assert res3.exit_code == 2


def test_resilient_parsing_and_help_bypass_constraints(runner):
    @click.command()
    @click.option("--ssl-cert")
    @click.option("--ssl-key", requires="ssl_cert")
    def cli(ssl_cert, ssl_key):
        click.echo("ok")

    help_res = runner.invoke(cli, ["--ssl-key", "k.pem", "--help"])
    assert help_res.exit_code == 0
    assert "Show this message and exit." in help_res.output

    with cli.make_context("cli", ["--ssl-key", "k.pem"], resilient_parsing=True) as ctx:
        assert ctx.params["ssl_key"] == "k.pem"


def test_invalid_constraint_declarations_rejected(runner):
    with pytest.raises(ValueError, match="cannot declare a constraint on itself"):
        click.Option(["--foo"], requires="foo")

    with pytest.raises(ValueError, match="non-empty"):
        click.Option(["--foo"], conflicts_with=[""])

    @click.command()
    @click.option("--foo", requires="missing_param")
    def cli(foo):
        pass

    res = runner.invoke(cli, ["--foo", "1"])
    assert res.exit_code == 2
    assert "unknown parameter" in res.output
''',
    ),
    "command-lifecycle-hooks": (
        "tests/test_lifecycle_hooks.py",
        [
            "test_command_before_and_after_invoke_hooks",
            "test_command_on_error_hook_receives_and_reraises",
            "test_context_propagated_hooks_across_group_subcommands",
            "test_invalid_lifecycle_phase_rejected",
        ],
        [
            "tests/test_commands.py",
            "tests/test_context.py",
            "tests/test_imports.py",
        ],
        '''import pytest

import click


def test_command_before_and_after_invoke_hooks(runner):
    events = []

    @click.command()
    @click.option("--name", default="world")
    def greet(name):
        events.append(("callback", name))
        click.echo(f"hello {name}")
        return f"greeted:{name}"

    @greet.before_invoke()
    def on_before(event):
        assert isinstance(event, click.LifecycleEvent)
        events.append((event.phase, event.command.name, dict(event.params)))

    @greet.after_invoke()
    def on_after(event):
        assert event.duration_ms is not None and event.duration_ms >= 0.0
        events.append((event.phase, event.result))

    res = runner.invoke(greet, ["--name", "click"])
    assert res.exit_code == 0
    assert events[0] == ("before_invoke", "greet", {"name": "click"})
    assert events[1] == ("callback", "click")
    assert events[2] == ("after_invoke", "greeted:click")


def test_command_on_error_hook_receives_and_reraises():
    seen = []

    @click.command()
    def fail_cmd():
        raise RuntimeError("boom")

    @fail_cmd.on_error()
    def handle_err(event):
        seen.append((event.phase, type(event.error).__name__, str(event.error), event.duration_ms))

    with pytest.raises(RuntimeError, match="boom"):
        fail_cmd.main([], standalone_mode=False)

    assert len(seen) == 1
    assert seen[0][0] == "on_error"
    assert seen[0][1] == "RuntimeError"
    assert seen[0][2] == "boom"
    assert seen[0][3] is not None and seen[0][3] >= 0.0


def test_context_propagated_hooks_across_group_subcommands():
    phases = []

    @click.group()
    def cli():
        pass

    @cli.command()
    def build():
        return "built"

    with cli.make_context("cli", ["build"]) as ctx:
        ctx.add_lifecycle_hook(
            "before_invoke",
            lambda ev: phases.append(("before", ev.command.name)),
            propagate=True,
        )
        ctx.add_lifecycle_hook(
            "after_invoke",
            lambda ev: phases.append(("after", ev.command.name, ev.result)),
            propagate=True,
        )
        result = cli.invoke(ctx)

    assert result == "built"
    assert ("before", "cli") in phases
    assert ("before", "build") in phases
    assert ("after", "build", "built") in phases


def test_invalid_lifecycle_phase_rejected():
    @click.command()
    def noop():
        pass

    with pytest.raises(ValueError, match="Unsupported lifecycle phase"):
        noop.add_lifecycle_hook("invalid_phase", lambda ev: None)  # type: ignore[arg-type]

    with noop.make_context("noop", []) as ctx:
        with pytest.raises(ValueError, match="Unsupported lifecycle phase"):
            ctx.add_lifecycle_hook("invalid_phase", lambda ev: None)  # type: ignore[arg-type]
''',
    ),
    "context-config-profiles": (
        "tests/test_context_profiles.py",
        [
            "test_profile_inheritance_and_group_resolution",
            "test_profile_precedence_with_cli_env_and_default_map",
            "test_profile_unknown_and_cycle_errors",
            "test_runtime_apply_profile_switches_defaults",
        ],
        [
            "tests/test_defaults.py",
            "tests/test_context.py",
            "tests/test_basic.py",
        ],
        '''import pytest

import click


def test_profile_inheritance_and_group_resolution(runner):
    profiles = {
        "base": {
            "serve": {"host": "127.0.0.1", "port": 8000, "workers": 1},
        },
        "eu": {
            "serve": {"host": "eu.example.internal"},
        },
        "prod": {
            "extends": ["base", "eu"],
            "serve": {"port": 443, "workers": 4},
        },
    }

    @click.group(context_settings={"profiles": profiles, "active_profile": "prod"})
    def cli():
        pass

    @cli.command()
    @click.option("--host")
    @click.option("--port", type=int)
    @click.option("--workers", type=int)
    def serve(host, port, workers):
        click.echo(f"{host}:{port}:{workers}")

    res = runner.invoke(cli, ["serve"])
    assert res.exit_code == 0
    assert res.output.strip() == "eu.example.internal:443:4"


def test_profile_precedence_with_cli_env_and_default_map(runner):
    profiles = {
        "staging": {"port": 8080, "host": "staging.local"},
    }

    @click.command()
    @click.option("--host", envvar="APP_HOST")
    @click.option("--port", type=int)
    def run(host, port):
        click.echo(f"{host}:{port}")

    # CLI option overrides profile
    cli_override = runner.invoke(
        run,
        ["--port", "9090"],
        default_map={"host": "explicit.local"},
        profiles=profiles,
        active_profile="staging",
    )
    assert cli_override.exit_code == 0
    assert cli_override.output.strip() == "explicit.local:9090"

    # Envvar overrides profile
    env_override = runner.invoke(
        run,
        [],
        env={"APP_HOST": "env.local"},
        profiles=profiles,
        active_profile="staging",
    )
    assert env_override.exit_code == 0
    assert env_override.output.strip() == "env.local:8080"


def test_profile_unknown_and_cycle_errors():
    @click.command()
    def cmd():
        pass

    with pytest.raises(ValueError, match="Unknown configuration profile"):
        click.Context(cmd, profiles={"dev": {}}, active_profile="missing")

    cyclic = {
        "a": {"extends": "b"},
        "b": {"extends": "a"},
    }
    with pytest.raises(ValueError, match="Cyclic profile inheritance"):
        click.Context(cmd, profiles=cyclic, active_profile="a")


def test_runtime_apply_profile_switches_defaults():
    profiles = {
        "dev": {"timeout": 5},
        "prod": {"timeout": 30},
    }

    @click.command()
    @click.option("--timeout", type=int)
    def cmd(timeout):
        return timeout

    with click.Context(cmd, profiles=profiles, active_profile="dev") as ctx:
        assert ctx.lookup_default("timeout") == 5
        ctx.apply_profile("prod", overlay_default_map=False)
        assert ctx.active_profile == "prod"
        assert ctx.lookup_default("timeout") == 30
''',
    ),
    "layered-config-loader": (
        "tests/test_layered_config.py",
        [
            "test_layered_toml_and_json_deep_merge_and_origins",
            "test_layered_config_list_append_and_section",
            "test_layered_config_error_handling_and_missing_ok",
            "test_layered_config_binds_to_click_default_map",
        ],
        [
            "tests/test_defaults.py",
            "tests/test_imports.py",
            "tests/test_utils/test_open_file.py",
        ],
        '''import json
import pytest

import click


def test_layered_toml_and_json_deep_merge_and_origins(tmp_path):
    sys_cfg = tmp_path / "system.toml"
    usr_cfg = tmp_path / "user.json"
    missing_cfg = tmp_path / "optional.toml"

    sys_cfg.write_text('[serve]\\nhost = "0.0.0.0"\\nport = 8000\\ntags = ["a"]\\n', encoding="utf-8")
    usr_cfg.write_text(json.dumps({"serve": {"port": 9000, "tags": ["b"]}}), encoding="utf-8")

    result = click.load_layered_config([sys_cfg, missing_cfg, usr_cfg])
    assert isinstance(result, click.LayeredConfigResult)
    assert result.values == {"serve": {"host": "0.0.0.0", "port": 9000, "tags": ["b"]}}
    assert result.loaded_files == (sys_cfg, usr_cfg)
    assert result.skipped_files == (missing_cfg,)
    assert result.origins["serve.host"] == sys_cfg
    assert result.origins["serve.port"] == usr_cfg
    assert result.origins["serve.tags"] == usr_cfg


def test_layered_config_list_append_and_section(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    override = tmp_path / "override.toml"

    pyproject.write_text('[tool.myapp]\\nplugins = ["core"]\\ndebug = false\\n', encoding="utf-8")
    override.write_text('[tool.myapp]\\nplugins = ["metrics"]\\ndebug = true\\n', encoding="utf-8")

    result = click.load_layered_config(
        [pyproject, override],
        list_strategy="append",
        section="tool.myapp",
    )
    assert result.values == {"plugins": ["core", "metrics"], "debug": True}


def test_layered_config_error_handling_and_missing_ok(tmp_path):
    missing = tmp_path / "nope.toml"
    with pytest.raises(click.FileError):
        click.load_layered_config([missing], missing_ok=False)

    bad_ext = tmp_path / "config.yaml"
    bad_ext.write_text("key: value\\n", encoding="utf-8")
    with pytest.raises(click.FileError):
        click.load_layered_config([bad_ext])

    bad_json = tmp_path / "broken.json"
    bad_json.write_text("{broken", encoding="utf-8")
    with pytest.raises(click.FileError):
        click.load_layered_config([bad_json])


def test_layered_config_binds_to_click_default_map(tmp_path, runner):
    base = tmp_path / "base.toml"
    proj = tmp_path / "project.json"
    base.write_text('[deploy]\\nregion = "us-east-1"\\nretries = 2\\n', encoding="utf-8")
    proj.write_text(json.dumps({"deploy": {"retries": 5}}), encoding="utf-8")

    cfg = click.load_layered_config([base, proj])

    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option("--region")
    @click.option("--retries", type=int)
    def deploy(region, retries):
        click.echo(f"{region}:{retries}")

    res = runner.invoke(cli, ["deploy"], default_map=cfg.values)
    assert res.exit_code == 0
    assert res.output.strip() == "us-east-1:5"
''',
    ),
}


def build_feature_and_regression_tests(candidate: FeatureCandidate) -> GeneratedTestBundle:
    """Return the feature test file and regression test selection for an accepted task."""
    entry = _FEATURE_TESTS.get(candidate.task_id)
    if entry is None:
        raise ClickSmithError(f"No test bundle registered for task {candidate.task_id!r}.")
    relpath, f2p_tests, p2p_files, content = entry
    return GeneratedTestBundle(
        relpath=relpath,
        content=content,
        classification=TestClassification(
            fail_to_pass_file=relpath,
            fail_to_pass_tests=f2p_tests,
            pass_to_pass_files=p2p_files,
        ),
    )
