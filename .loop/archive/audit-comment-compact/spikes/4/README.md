---
type: spike
title: Spike audit-comment-compact/4
description: with fixes and evidence folded away and short page names, is the visible comment under 3,000 bytes on every live run?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T15:59:39+00:00'
slug: audit-comment-compact
n: 4
outcome_written: true
---

# Spike audit-comment-compact/4

with fixes and evidence folded away and short page names, is the visible comment under 3,000 bytes on every live run?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_visible.sh
```

## Outcome

The risk does not hold for the layout the plan takes: the counts line, the summary's first sentence, one bullet per finding (title, short claim such as ADR 0060:18, first sentence of its summary), and the holding pages by short name, with fixes and evidence in <details>. Over the 5 live reports the visible part is 524 to 2,594 bytes, against 3,678 to 14,264 bytes for report.md today. No run can fail on length, since nothing is capped.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_visible.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_visible.sh`, which the command used
