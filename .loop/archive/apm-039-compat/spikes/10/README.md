---
type: spike
title: Spike apm-039-compat/10
description: does apm uninstall of kmctl then an APM 0.39.3 install of the script-hook package, over a 0.33.0 kmctl v1.0.0 install, leave exactly one kmctl hook in Claude Code and Antigravity, no stale okf Stop entries, and succeed in -g scope?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T09:36:44+00:00'
slug: apm-039-compat
n: 10
outcome_written: true
---

# Spike apm-039-compat/10

does apm uninstall of kmctl then an APM 0.39.3 install of the script-hook package, over a 0.33.0 kmctl v1.0.0 install, leave exactly one kmctl hook in Claude Code and Antigravity, no stale okf Stop entries, and succeed in -g scope?

The command exited 1:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6b/probe.py
```

## Outcome

Superseded by spike:apm-039-compat/12. This run's parser read Antigravity's `.agents/hooks.json` as Claude's shape (events under `hooks`), but Antigravity nests them under `apm`, so every Antigravity count here reads 0 and is wrong. The Claude counts and the -g result match run 12. Do not cite this run.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6b/probe.py`, which the command used
