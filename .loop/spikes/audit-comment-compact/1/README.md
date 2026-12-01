---
type: spike
title: Spike audit-comment-compact/1
description: how far over summary 400 / finding summary 300 / fix 300 character caps are the live reread reports?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T15:59:34+00:00'
slug: audit-comment-compact
n: 1
outcome_written: true
---

# Spike audit-comment-compact/1

how far over summary 400 / finding summary 300 / fix 300 character caps are the live reread reports?

The command exited 1:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_caps.sh
```

## Outcome

The risk holds for hard caps. Over the 5 live reports, 5 of 5 summaries were over 400 characters (max 2547), 19 of 21 finding summaries over 300 (max 616), 16 of 21 fixes over 300 (max 544). The plan drops caps.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_caps.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_caps.sh`, which the command used
