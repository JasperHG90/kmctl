---
type: spike
title: Spike audit-keeps-state/3
description: does a workflow_dispatch run started with --ref on a branch leave its check on that branch head commit?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T19:00:43+00:00'
slug: audit-keeps-state
n: 3
outcome_written: true
---

# Spike audit-keeps-state/3

does a workflow_dispatch run started with --ref on a branch leave its check on that branch head commit?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_dispatch_ref.sh
```

## Outcome

A dispatch started with --ref on a branch runs at that branch's head commit and leaves its check there. On a throwaway branch spike/dispatch-check (deleted after), whose knowledge-audit.yml was a one-job dispatch-only workflow, `gh workflow run knowledge-audit.yml --ref spike/dispatch-check -f pr=0` gave run 46053518376 at the branch head ef25e77e, and the check run "audit" sat on that commit, the one a pull request's required check reads. The branch's own copy of the workflow ran, while main's copy has a workflow_dispatch trigger of its own.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_dispatch_ref.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_dispatch_ref.sh`, which the command used
