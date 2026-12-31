---
type: spike
title: Spike apm-039-compat/5
description: does APM 0.39.3 deploy a SessionStart hook running a script at the sub-package root (sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh") for claude project, claude -g and antigravity project, with the script exiting 0 without kmctl?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T08:33:44+00:00'
slug: apm-039-compat
n: 5
outcome_written: true
---

# Spike apm-039-compat/5

does APM 0.39.3 deploy a SessionStart hook running a script at the sub-package root (sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh") for claude project, claude -g and antigravity project, with the script exiting 0 without kmctl?

The command exited 0:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r1/probe.py
```

## Outcome

APM 0.39.3 accepted the root-level hook (`sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"`) in all 3 installs, with 0 "Cannot verify" refusals. All 16 checks passed.
- Claude, project: the hook lands in `.claude/settings.json` as `sh "${CLAUDE_PROJECT_DIR}/.claude/hooks/claude/kmctl-briefing.sh"`, and the script is there. Claude, `-g` (scratch HOME and CLAUDE_CONFIG_DIR): the hook is `sh "$HOME/.claude/hooks/claude/kmctl-briefing.sh"` and the script is there. The real ~/.claude/settings.json was not touched.
- Antigravity, project: `.agents/hooks.json` holds `sh "./hooks/antigravity/kmctl-briefing.sh"`, which resolves from `.agents/` to the copied script.
- With PATH=/usr/bin:/bin and no kmctl, each deployed script exits 0, and Antigravity's prints `{}`. This settles R1 for the root-level shape, so the plan's paths stand.
- Limits: local-path dependencies only, not a git subfolder at a tag. APM copies the whole sub-package root except `.apm/` next to the script (here apm.yml; an earlier manual run with a nested .git copied that too). The `-g` command names `$HOME/.claude` while settings go to CLAUDE_CONFIG_DIR; the run kept the two equal, so a different CLAUDE_CONFIG_DIR was not tested.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r1/probe.py`, which the command used
