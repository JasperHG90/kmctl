---
type: spike
title: Spike apm-039-compat/2
description: 'does skills: ["*"] on okf-skills inside kmctl''s package make APM 0.39.3 deploy okf loose (no native plugin) and keep the bundle and kmctl MCP servers, on fresh install and re-run?'
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T08:33:37+00:00'
slug: apm-039-compat
n: 2
outcome_written: true
---

# Spike apm-039-compat/2

does skills: ["*"] on okf-skills inside kmctl's package make APM 0.39.3 deploy okf loose (no native plugin) and keep the bundle and kmctl MCP servers, on fresh install and re-run?

The command exited 0:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2/r2_okf_loose.py
```

## Outcome

Same check as spike 4 and it exited 0, but its stdout was cut to the last 20,000 characters by a full apm.lock.yaml dump, so the per-check PASS lines were lost.
Spike 4 reran it with a shorter lock summary; cite spike 4, not this one.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/r2_okf_loose.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2/r2_okf_loose.py`, which the command used
