import pytest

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
