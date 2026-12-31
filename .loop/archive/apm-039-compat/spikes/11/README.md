---
type: spike
title: Spike apm-039-compat/11
description: 'does a fresh user-scope (apm install -g, no prior 0.33.0 history) install of the patched kmctl package with APM 0.39.3 deploy okf-skills loose with skills: ["*"], or does it go native plugin or fail?'
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T09:36:17+00:00'
slug: apm-039-compat
n: 11
outcome_written: true
---

# Spike apm-039-compat/11

does a fresh user-scope (apm install -g, no prior 0.33.0 history) install of the patched kmctl package with APM 0.39.3 deploy okf-skills loose with skills: ["*"], or does it go native plugin or fail?

The command exited 1:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2g/probe.py
```

## Outcome

The risk is real in user scope. A fresh `apm install -g --target claude <patched pkg>` under APM 0.39.3, with HOME and CLAUDE_CONFIG_DIR empty and no 0.33.0 history, **exited 0 but deployed 0 okf skills**: APM printed "Parked native plugin scaccogatto/okf-skills: Claude loads whole plugins, so its skills: selection cannot be honored". okf was neither loose (no okf skill in `<cfg>/skills/` or `~/.agents/skills/`) nor native (no plugin dir, no `enabledPlugins`). The rest landed: kmctl's 8 skills, the auditor agent, 4 rules, one SessionStart hook `sh "$HOME/.claude/hooks/claude/kmctl-briefing.sh"`, and MCP servers `bundle` and `kmctl` in `<cfg>/.claude.json`.
`--legacy-skill-paths`, the only skill-layout flag in `apm install --help`, gave the same parked result. APM's own source (`apm_cli/claude_plugins/admission.py`, 0.39.3) says it outright: "Only a Claude-format plugin at project scope deploys loose under a skills: selection; at user scope it parks". APM offers just two ways out in user scope: drop `skills:` so okf goes native (spike 8 shows that fails over a 0.33.0 install), or exclude Claude from the dependency's targets, which also leaves Claude with no okf skills.
So `skills: ["*"]` settles R2 for project scope only (spike 4). In `-g` there is no loose route for okf. Limits: local-path package, not a git tag. The real /home/vscode/.claude/settings.json was unchanged (0 kmctl lines before and after).

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2g/probe.py`, which the command used
