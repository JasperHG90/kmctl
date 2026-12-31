---
type: spike
title: Spike audit-required-status/2
description: does a ruleset requiring a context from integration 15368 accept a commit status a dispatch run posts, unblocking the pull request?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T09:42:49+00:00'
slug: audit-required-status
n: 2
outcome_written: true
---

# Spike audit-required-status/2

does a ruleset requiring a context from integration 15368 accept a commit status a dispatch run posts, unblocking the pull request?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_gate.sh
```

## Outcome

The risk does not hold, now for the gate itself. A temporary ruleset (28287138, deleted after) required {context: audit-spike, integration_id: 15368} on a throwaway base branch. A pull request into it (#86, closed after) was BLOCKED until a dispatch run (46131678588) posted audit-spike as success with its GITHUB_TOKEN, then UNSTABLE, which is mergeable with only optional checks pending. A ruleset entry with the GitHub Actions app id accepts a commit status from a dispatch run.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_gate.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_gate.sh`, which the command used
