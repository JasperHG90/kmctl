---
type: spike
title: Spike audit-eval-langsmith/1
description: can concurrent in-process aevaluate() targets (langsmith 0.16.2, max_concurrency 2) each run the reread on their own worktree, with instrument_all() once per process, without mixing spans or file reads between cases?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-29T19:06:22+00:00'
slug: audit-eval-langsmith
n: 1
outcome_written: true
---

# Spike audit-eval-langsmith/1

can concurrent in-process aevaluate() targets (langsmith 0.16.2, max_concurrency 2) each run the reread on their own worktree, with instrument_all() once per process, without mixing spans or file reads between cases?

The command exited 1:

```
uv run --no-config --with langsmith[otel]==0.16.2 --with pydantic-ai-slim[openai]==2.57.0 --with opentelemetry-exporter-otlp --with pyyaml --with opentelemetry-proto python /tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike-eval-r2/spike_inproc.py action/agent.py
```

## Outcome

Exit 1 came from a wrong check, not from mixing. Two cases ran at once (max concurrent targets 2); each read_file read only its own temp dir (MARKER-A / MARKER-B) and each case's invoke_agent and execute_tool spans sat in its own target run's trace with parent = that run's id. The failing check counted the two `AsyncTarget` spans that the hybrid-mode client exports itself: they carry fresh trace ids, not the run tree's, so they sit apart from the agent spans. That is a placement fact for risk 1, not a leak between cases. Does not settle risk 2; spike 2 reruns with the check limited to agent spans.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_inproc.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike-eval-r2/spike_inproc.py`, which the command used
