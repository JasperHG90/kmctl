---
type: spike
title: Spike audit-severity-threshold/1
description: how many findings would one pull request comment hold at min_severity low, over every live audit run?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T15:02:17+00:00'
slug: audit-severity-threshold
n: 1
outcome_written: true
---

# Spike audit-severity-threshold/1

how many findings would one pull request comment hold at min_severity low, over every live audit run?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_noise.sh
```

## Outcome

The risk does not hold on what exists. Over the 4 live pull request runs of the knowledge audit (45993462202, 45997792761, 46007861559, 46016947512; the last is listed twice because gh returned it twice), a comment at min_severity low would hold 6, 3, 1 and 3 findings; at high it held 1, 0, 0 and 0. Four runs on two pull requests is a small sample, so min_severity stays an input a repository can raise.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_noise.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_noise.sh`, which the command used
