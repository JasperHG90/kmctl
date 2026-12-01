---
type: spike
title: Spike audit-comment-compact/3
description: does showing only the first sentence of each field keep the visible comment under 3,000 bytes on every live run?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T15:59:37+00:00'
slug: audit-comment-compact
n: 3
outcome_written: true
---

# Spike audit-comment-compact/3

does showing only the first sentence of each field keep the visible comment under 3,000 bytes on every live run?

The command exited 1:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_visible.sh
```

## Outcome

Showing the first sentence of each field, with the fix visible and full paths, leaves the visible part at up to 5,233 bytes; the fixes and long paths are most of it.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_visible.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_visible.sh`, which the command used
