---
type: spike
title: Spike apm-039-compat/7
description: 'which APM release is the first that deploys all four okf skills when kmctl declares okf-skills with skills: ["*"], and does that release park okf as a native plugin without it?'
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T08:39:07+00:00'
slug: apm-039-compat
n: 7
outcome_written: true
---

# Spike apm-039-compat/7

which APM release is the first that deploys all four okf skills when kmctl declares okf-skills with skills: ["*"], and does that release park okf as a native plugin without it?

The command exited 0:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r4/r4_floor.py
```

## Outcome

Bisecting apm-cli 0.33.0..0.39.3 with a fresh `apm install --target claude` (no approve) of kmctl's package with okf-skills as `{git, ref: a8b9642, skills: ["*"]}`: **0.39.0 is the floor**, first to deploy 4/4 okf skills (okf, validate, backfill, visualize); 0.39.0 and 0.39.3 pass, 0.38.1, 0.38.0 and 0.37.0 fail, 0.33.0 fails.
How it fails differs: 0.33.0 exits 0 with "Skill selection matched no available skills" and 0 okf skills (silent), but 0.37.0, 0.38.0 and 0.38.1 exit 1 ("1 package failed ... Requested: *. Available: backfill, okf, validate, visualize") and commit nothing, so the whole kmctl install fails there.
Without `skills: ["*"]` (plain shorthand), both 0.38.1 and 0.39.0 print "Parked native plugin scaccogatto/okf-skills: it ships displayName" and deploy 0 okf skills, so native-plugin parking starts at or before 0.38.1: it does not coincide with the 0.39.0 floor, and 0.38.x deploys no okf skills with either form.
Settles R4: the risk is real and the floor is 0.39.0. Limits: bisect assumes the behaviour changes once; 0.34.0 to 0.36.1 were not run (0.37.0 fails, so they are taken as failing); claude target only, local-path package, one run each.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/r4_floor.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r4/r4_floor.py`, which the command used
