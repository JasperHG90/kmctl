---
type: spike
title: Spike audit-required-status/1
description: does a commit status a workflow_dispatch run posts with GITHUB_TOKEN show in a pull request checks, from the github-actions app?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T09:37:25+00:00'
slug: audit-required-status
n: 1
outcome_written: true
---

# Spike audit-required-status/1

does a commit status a workflow_dispatch run posts with GITHUB_TOKEN show in a pull request checks, from the github-actions app?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_status.sh
```

## Outcome

The risk does not hold. A one-job dispatch-only workflow on a throwaway branch posted the commit status "audit-spike" with its own GITHUB_TOKEN (statuses: write); run 46131252068 at 3a3ccc2e. A draft pull request from that branch (#85, closed and deleted after) showed it in its status rollup as "audit-spike SUCCESS", created by github-actions[bot], the GitHub Actions app main's ruleset names (integration 15368). A check run from a dispatch is not in a pull request's rollup; a commit status is.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_status.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_status.sh`, which the command used
