---
type: spike
title: Spike audit-keeps-state/2
description: does a workflow_dispatch run check show on its commit, and is knowledge-audit.yml on main so it can be dispatched?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T18:56:29+00:00'
slug: audit-keeps-state
n: 2
outcome_written: true
---

# Spike audit-keeps-state/2

does a workflow_dispatch run check show on its commit, and is knowledge-audit.yml on main so it can be dispatched?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_dispatch.sh
```

## Outcome

The risk does not hold. The newest workflow_dispatch run in the repository (45852994754, Release) left 5 check runs from its check suite on its head commit, so a dispatched run's check shows on the commit a pull request's required check reads. knowledge-audit.yml is on main, which dispatching it by name needs; a dispatch with --ref runs that ref's copy of the file.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_dispatch.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_dispatch.sh`, which the command used
