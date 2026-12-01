---
type: spike
title: Spike audit-comment-compact/2
description: how far over summary 600 / finding summary 400 / fix 400 caps are the live reread reports, without the holds paragraph?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T15:59:35+00:00'
slug: audit-comment-compact
n: 2
outcome_written: true
---

# Spike audit-comment-compact/2

how far over summary 600 / finding summary 400 / fix 400 caps are the live reread reports, without the holds paragraph?

The command exited 1:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_caps.sh
```

## Outcome

Still holds with looser caps and the holds paragraph removed: summaries up to 2199 (3.7x a 600 cap), 13 of 21 finding summaries over 400. Caps would send most real reports back.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_caps.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_caps.sh`, which the command used
