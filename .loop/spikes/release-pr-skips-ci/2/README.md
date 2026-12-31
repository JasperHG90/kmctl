---
type: spike
title: Spike release-pr-skips-ci/2
description: does a ruleset requiring a context from integration 15368 accept a commit status a pull_request-event run posts with GITHUB_TOKEN on a person's pushed commit?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T20:03:05+00:00'
slug: release-pr-skips-ci
n: 2
outcome_written: true
---

# Spike release-pr-skips-ci/2

does a ruleset requiring a context from integration 15368 accept a commit status a pull_request-event run posts with GITHUB_TOKEN on a person's pushed commit?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike_pr_gate.sh
```

## Outcome

The risk does not hold. A temporary ruleset (28600956, deleted after) required {context: pr-spike, integration_id: 15368} on a throwaway base branch. A person (the operator's gh login) pushed a head branch whose only pull_request workflow posted pr-spike on the pull request's head commit with its GITHUB_TOKEN (statuses: write). Opening pull request #107 (closed, both branches deleted after) started run 46958837899 with event pull_request; it posted pr-spike success, created by github-actions[bot], and the pull request read CLEAN. This spike did not read the state before the run posted; spike:audit-required-status/2 showed the same ruleset shape reads BLOCKED until the status lands. So a pull_request run on a person's push can post the four statuses on the new head of a version pull request.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_pr_gate.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike_pr_gate.sh`, which the command used
