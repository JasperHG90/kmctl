---
type: spike
title: Spike audit-comment-per-run/1
description: 'can a workflow GITHUB_TOKEN with pull-requests: write hide a PR comment as outdated with minimizeComment?'
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T17:46:42+00:00'
slug: audit-comment-per-run
n: 1
outcome_written: true
---

# Spike audit-comment-per-run/1

can a workflow GITHUB_TOKEN with pull-requests: write hide a PR comment as outdated with minimizeComment?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_minimize.sh
```

## Outcome

The risk does not hold. A dispatch-only workflow with pull-requests: write on a throwaway branch (run 46172223161) posted a comment on a draft pull request (#87, closed after) and hid it with GraphQL minimizeComment, classifier OUTDATED, using its own GITHUB_TOKEN and the comment's node_id from the REST response. Read back: author github-actions, isMinimized true, minimizedReason outdated.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_minimize.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_minimize.sh`, which the command used
