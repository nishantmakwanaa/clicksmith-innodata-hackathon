import pytest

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
