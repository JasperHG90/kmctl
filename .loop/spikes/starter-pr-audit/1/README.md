---
type: spike
title: Spike starter-pr-audit/1
description: does copier skip a conditionally named file, and does copier update move a pin in it without a conflict?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T12:55:54+00:00'
slug: starter-pr-audit
n: 1
outcome_written: true
---

# Spike starter-pr-audit/1

does copier skip a conditionally named file, and does copier update move a pin in it without a conflict?

The command exited 1:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_copier.sh
```

## Outcome

Runs 1 and 2 failed on the script, not on copier: run 1 pinned a copier version that does not exist (copier@9), run 2 named the question `on`, which YAML reads as a boolean key. Neither says anything about the risk.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_copier.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_copier.sh`, which the command used
