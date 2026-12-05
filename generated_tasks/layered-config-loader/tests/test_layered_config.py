import json
import pytest

import click


def test_layered_toml_and_json_deep_merge_and_origins(tmp_path):
    sys_cfg = tmp_path / "system.toml"
    usr_cfg = tmp_path / "user.json"
    missing_cfg = tmp_path / "optional.toml"

    sys_cfg.write_text('[serve]\nhost = "0.0.0.0"\nport = 8000\ntags = ["a"]\n', encoding="utf-8")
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

    pyproject.write_text('[tool.myapp]\nplugins = ["core"]\ndebug = false\n', encoding="utf-8")
    override.write_text('[tool.myapp]\nplugins = ["metrics"]\ndebug = true\n', encoding="utf-8")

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
    bad_ext.write_text("key: value\n", encoding="utf-8")
    with pytest.raises(click.FileError):
        click.load_layered_config([bad_ext])

    bad_json = tmp_path / "broken.json"
    bad_json.write_text("{broken", encoding="utf-8")
    with pytest.raises(click.FileError):
        click.load_layered_config([bad_json])


def test_layered_config_binds_to_click_default_map(tmp_path, runner):
    base = tmp_path / "base.toml"
    proj = tmp_path / "project.json"
    base.write_text('[deploy]\nregion = "us-east-1"\nretries = 2\n', encoding="utf-8")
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
