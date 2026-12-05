import pytest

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
