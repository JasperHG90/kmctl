---
type: spike
title: Spike apm-039-compat/18
description: 'does the documented one-time switch (project: 0.39.3 install keeping apm.lock.yaml; -g: 0.39.3 uninstall then install) from a 0.33.0 kmctl v1.0.0 install leave exactly one script kmctl hook per harness and okf as four loose skills?'
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T10:00:17+00:00'
slug: apm-039-compat
n: 18
outcome_written: true
---

# Spike apm-039-compat/18

does the documented one-time switch (project: 0.39.3 install keeping apm.lock.yaml; -g: 0.39.3 uninstall then install) from a 0.33.0 kmctl v1.0.0 install leave exactly one script kmctl hook per harness and okf as four loose skills?

The command exited 1:

```
python3 /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6c/probe.py /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6c
```

## Outcome

Path B (`-g`, claude) is clean: `apm uninstall -g` with 0.39.3 (exit 0) removed everything, then `apm install -g --target claude <pkg>` (exit 0) left 1 kmctl SessionStart handler, the script form (`sh "$HOME/.claude/hooks/claude/kmctl-briefing.sh"`), okf's four skills under the config dir's skills/, and no enabledPlugins.
Path A (project scope, [claude, antigravity], keeping `apm.lock.yaml`) **fails**: the 0.39.3 install exited 1 with "Installation failed with 28 error(s)... No install transaction changes were committed". The 28 errors match the 28 files 0.33.0 wrote under `.claude/skills/` and `.agents/skills/` for okf, validate, backfill and visualize. Each one is "Skipped ...: no trustworthy local deployment baseline": the four new skill-folder packages refuse to overwrite files the old whole-repo `scaccogatto/okf-skills` package owned. So the project stays on 0.33.0's state: 1 inline kmctl hook in each harness and okf Stop `.agents/hooks/okf-skills/...`.
R6 is not settled. The four-skill-folder okf declaration breaks spike 12's project-scope path (which kept the lockfile and used okf with `skills: ["*"]`). The switch needs another step, for example uninstalling kmctl or moving the okf skill folders aside first, and this spike did not test one.
The real /home/vscode/.claude/settings.json had 0 kmctl lines before and after, byte for byte unchanged. Limits: the patched package was a local path, not a git tag. The probe kept only the end of each command's output, so the error list is truncated; the count of 28 comes from the files.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6c/probe.py`, which the command used
