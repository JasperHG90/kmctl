---
type: spike
title: Spike release-pr-skips-ci/1
description: does a commit status a pull_request-event run posts with GITHUB_TOKEN satisfy main's required checks (merged PRs whose final audit status came from such a run)?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T20:03:04+00:00'
slug: release-pr-skips-ci
n: 1
outcome_written: true
---

# Spike release-pr-skips-ci/1

does a commit status a pull_request-event run posts with GITHUB_TOKEN satisfy main's required checks (merged PRs whose final audit status came from such a run)?

The command exited 1:

```
/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike_pr_status.sh
```

## Outcome

Inconclusive, superseded by spike:release-pr-skips-ci/2. This read-only pass looked for merged pull requests whose final head commit got its required `audit` success from a pull_request-event run, and found none (exit 1). The 11 most recent merged pull requests (#88 to #105) show `audit` still pending at their head, so they were merged past the gate, and a merge proves nothing about whether a status satisfies the ruleset. Answering it needed a live gate, which spike 2 ran.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_pr_status.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike_pr_status.sh`, which the command used
