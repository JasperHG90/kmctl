---
type: spike
title: Spike audit-eval-langsmith/2
description: can concurrent in-process aevaluate() targets (langsmith 0.16.2, max_concurrency 2) each run the reread on their own worktree, with instrument_all() once per process, without mixing spans or file reads between cases?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-29T19:07:23+00:00'
slug: audit-eval-langsmith
n: 2
outcome_written: true
---

# Spike audit-eval-langsmith/2

can concurrent in-process aevaluate() targets (langsmith 0.16.2, max_concurrency 2) each run the reread on their own worktree, with instrument_all() once per process, without mixing spans or file reads between cases?

The command exited 0:

```
uv run --no-config --with langsmith[otel]==0.16.2 --with pydantic-ai-slim[openai]==2.57.0 --with opentelemetry-exporter-otlp --with pyyaml --with opentelemetry-proto python /tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike-eval-r2/spike_inproc.py action/agent.py
```

## Outcome

The risk does not hold for mixing. langsmith 0.16.2 `aevaluate(max_concurrency=2)` ran two async in-process targets at once (max concurrent 2). Each target built `action/agent.py`'s Workspace at its own temp dir and called `run_agent` with a FunctionModel, after one `configure()` and one `Agent.instrument_all()` for the process. Each read_file got only its own marker and read only its own dir. With `LANGSMITH_TRACING_MODE=hybrid`, each case's `invoke_agent`, `chat` and `execute_tool` spans carried that case's target run trace id, and `invoke_agent`'s parent was that run's id, first 8 bytes. No agent span landed in the other case's trace or outside both. agent.py keeps no module-level state that leaked; the target contract needs no subprocess.
Limits: offline, against a fake LangSmith server; temp dirs, not git worktrees; 2 cases. The hybrid client's own `AsyncTarget` spans carry fresh trace ids that do not match the run tree's, and LangSmith maps a span id to a run id right-aligned, so whether the agent spans show under the row in the real UI is still risk 1.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_inproc.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike-eval-r2/spike_inproc.py`, which the command used
