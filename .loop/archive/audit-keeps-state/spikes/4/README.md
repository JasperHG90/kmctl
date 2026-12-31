---
type: spike
title: Spike audit-keeps-state/4
description: on a pull_request run, is the previous run head commit fetched by the full-history checkout?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T19:03:56+00:00'
slug: audit-keeps-state
n: 4
outcome_written: true
---

# Spike audit-keeps-state/4

on a pull_request run, is the previous run head commit fetched by the full-history checkout?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_head.sh
```

## Outcome

The previous head is in the checkout. The newer pull_request run 46051807839 (head a4410f58) fetched +refs/heads/*:refs/remotes/origin/* as well as the per-run merge ref, and the older run's head ee834ce0 is an ancestor of the newer head (compare: ahead). The merge commit HEAD points at is built per run and is not fetched again, so a report must record the pull request's head commit, not HEAD.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_head.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_head.sh`, which the command used
