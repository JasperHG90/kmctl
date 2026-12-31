---
type: spike
title: Spike apm-039-compat/9
description: 'does a fresh user-scope (apm install -g, no prior 0.33.0 history) install of the patched kmctl package with APM 0.39.3 deploy okf-skills loose with skills: ["*"], or does it go native plugin or fail?'
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T09:35:49+00:00'
slug: apm-039-compat
n: 9
outcome_written: true
---

# Spike apm-039-compat/9

does a fresh user-scope (apm install -g, no prior 0.33.0 history) install of the patched kmctl package with APM 0.39.3 deploy okf-skills loose with skills: ["*"], or does it go native plugin or fail?

The command exited 0:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2g/probe.py
```

## Outcome

Discarded: false positive. The probe exited 0, but its loose-skill check matched okf's SKILL.md in APM's git cache (`~/.cache/apm/git/checkouts_v1/...`), not a deployed skill. The run itself showed the opposite: the fresh `-g` install exited 0, but APM printed "Parked native plugin scaccogatto/okf-skills: Claude loads whole plugins, so its skills: selection cannot be honored", and no okf skill landed in `<cfg>/skills/` (only kmctl's 8). See spike 10 for the corrected check. The real /home/vscode/.claude/settings.json was unchanged.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2g/probe.py`, which the command used
