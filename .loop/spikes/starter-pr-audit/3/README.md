---
type: spike
title: Spike starter-pr-audit/3
description: does copier skip a conditionally named file, and does copier update move a pin in it without a conflict?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T12:55:58+00:00'
slug: starter-pr-audit
n: 3
outcome_written: true
---

# Spike starter-pr-audit/3

does copier skip a conditionally named file, and does copier update move a pin in it without a conflict?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_copier.sh
```

## Outcome

The risk does not hold. On a scratch template with a file named {% if pr_audit %}audit.yml{% endif %}.jinja, the default copy wrote no file; pr_audit=true wrote it with the pin at v1; after the project added a step below the anchor and committed, copier update --data ref=v2 moved the pin to v2, kept the step, and left no conflict.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_copier.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_copier.sh`, which the command used
