# Structured Command Lifecycle Events and Hooks

## Problem & Context
Click offers Group.result_callback (which runs only after Group subcommands) and Context.call_on_close (cleanup without execution metadata). Add structured before_invoke, after_invoke, and on_error lifecycle hooks with LifecycleEvent payloads for both Command and Group invocations.

## Expected Behavior
- Provide click.LifecycleEvent carrying phase, command, ctx, params, result, error, and duration_ms.
- Provide Command.add_lifecycle_hook(phase, callback) plus @cmd.before_invoke(), @cmd.after_invoke(), and @cmd.on_error() decorators.
- Provide Context.add_lifecycle_hook(phase, callback, propagate=False) so parent contexts can observe child command invocations when propagate=True.
- Hooks execute deterministically in registration order during Command.invoke.

## Public API / CLI Contract
- click.LifecycleEvent(phase, command, ctx, params, result=None, error=None, duration_ms=None)
- Command.add_lifecycle_hook(phase: Literal['before_invoke', 'after_invoke', 'on_error'], callback)
- Command.before_invoke() / Command.after_invoke() / Command.on_error()
- Context.add_lifecycle_hook(phase, callback, propagate: bool = False)

## Requirements & Constraints
- Reject unsupported lifecycle phase names with ValueError.
- Invoke 'before_invoke' hooks before self.callback executes.
- Invoke 'after_invoke' hooks with the callback return value and elapsed duration_ms >= 0.0.
- Invoke 'on_error' hooks with the raised BaseException and duration_ms, then re-raise the original exception.
- Constraint: Preserve existing Group.result_callback and Context.call_on_close behavior.
- Constraint: Keep 'import click' lightweight without adding disallowed eager top-level stdlib imports.

## Edge Cases & Compatibility
- Propagated hooks registered on a parent Group context must fire for invoked subcommands.
- Non-propagated context hooks fire only for the context they are registered on.
- Commands with callback=None still fire before_invoke and after_invoke cleanly.
- Compatibility: Commands without lifecycle hooks behave identically to baseline.

## Non-Goals
- Do not replace or alter Group.result_callback or Context.call_on_close semantics.
- Do not import heavy stdlib modules eagerly in click/__init__.py.

## Measurable Acceptance Criteria
- before_invoke hooks execute in registration order before the command callback.
- after_invoke hooks receive result and non-negative duration_ms after callback returns.
- on_error hooks receive the raised exception and re-raise the original exception.
- Propagated Context hooks fire for nested subcommand invocations.

## Examples
```python
events = []
@click.command()
def ping(): return 'pong'
@ping.after_invoke()
def record(event): events.append((event.phase, event.result))
```
