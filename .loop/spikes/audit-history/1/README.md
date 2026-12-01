---
type: spike
title: Spike audit-history/1
description: how large is a pull request full report history and its digest, over the runs on PR 83?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T09:39:13+00:00'
slug: audit-history
n: 1
outcome_written: true
---

# Spike audit-history/1

how large is a pull request full report history and its digest, over the runs on PR 83?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_size.sh
```

## Outcome

The risk does not hold. The 9 successful audit runs on pull request #83 made reports of 7,058 to 16,844 bytes, 106,386 in all; 100 runs at the largest would be 1.7 MB. A digest of all 9 (one line per run and per finding) is 41 lines, so a cap of 60 lines keeps about a dozen runs and drops the oldest first.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_size.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_size.sh`, which the command used
