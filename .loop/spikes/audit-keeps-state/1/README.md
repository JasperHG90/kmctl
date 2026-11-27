---
type: spike
title: Spike audit-keeps-state/1
description: 'how often does a reread run raise findings on pages the previous run passed, over the runs on PR #83?'
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T18:56:28+00:00'
slug: audit-keeps-state
n: 1
outcome_written: true
---

# Spike audit-keeps-state/1

how often does a reread run raise findings on pages the previous run passed, over the runs on PR #83?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_churn.sh
```

## Outcome

Runs raise findings on pages the previous run passed. Over the 6 successful pull request runs on pr-reread-only (#83), 5 findings landed on pages the run before had checked and passed (0, 1, 1, 0 and 3 per run); the last run's 3 findings were all of that kind.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_churn.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_churn.sh`, which the command used
