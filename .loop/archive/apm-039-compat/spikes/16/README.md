---
type: spike
title: Spike apm-039-compat/16
description: Do okf-skills' four skill folders, as pinned folder dependencies, install loose with APM 0.39.3 at project and user scope, with no plugin, parking or approval?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T09:56:40+00:00'
slug: apm-039-compat
n: 16
outcome_written: true
---

# Spike apm-039-compat/16

Do okf-skills' four skill folders, as pinned folder dependencies, install loose with APM 0.39.3 at project and user scope, with no plugin, parking or approval?

The command exited 0:

```
python3 /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-okfdirs/probe.py /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-okfdirs
```

## Outcome

Settles R2 for both scopes. okf-skills declared as its four skill folders (scaccogatto/okf-skills/skills/{okf,validate,backfill,visualize}#a8b96420), not the whole repo, installed loose with APM 0.39.3: all four skills under .claude/skills/ and .agents/skills/ at project scope and under the user config skills/ at -g, with no .agents/plugins/, no enabledPlugins, nothing parked and no apm approve. Each folder has no .claude-plugin/plugin.json, so APM never takes the native-plugin path. Not deployed: okf's own bundle MCP server (kmctl declares its own at the same commit) and its Stop hook (dormant unless a bundle sets upkeep: enforced). Limit: a local-path wrapper package, not kmctl's package at a git tag.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
