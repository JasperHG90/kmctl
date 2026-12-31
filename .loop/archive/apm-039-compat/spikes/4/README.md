---
type: spike
title: Spike apm-039-compat/4
description: 'does skills: ["*"] on okf-skills inside kmctl''s package make APM 0.39.3 deploy okf loose (no native plugin) and keep the bundle and kmctl MCP servers, on fresh install and re-run?'
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T08:33:35+00:00'
slug: apm-039-compat
n: 4
outcome_written: true
---

# Spike apm-039-compat/4

does skills: ["*"] on okf-skills inside kmctl's package make APM 0.39.3 deploy okf loose (no native plugin) and keep the bundle and kmctl MCP servers, on fresh install and re-run?

The command exited 0:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2/r2_okf_loose.py
```

## Outcome

With okf-skills written as `{git, ref: a8b9642, skills: ["*"]}` in a copy of kmctl's package, a fresh `apm install --target claude,antigravity` under APM 0.39.3 (no `apm approve`, no executables block) exited 0 and deployed 4/4 okf skills (okf, validate, backfill, visualize) to both `.claude/skills/` and `.agents/skills/`, made no `.agents/plugins/` and wrote no `enabledPlugins`; `.mcp.json` holds both `bundle` and `kmctl`.
A second install on the existing lock gave the same result on every check.
APM still prints "Parked MCP server 'bundle' from transitive package scaccogatto/okf-skills": that is okf's own server, and the `bundle` kmctl's package declares lands anyway. Expect that warning in install output; it is not a failure.
This settles R2: `skills: ["*"]` stops the native-plugin path and keeps both MCP servers. Limit: ran with a local-path copy of the package, not a git install of kmctl.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/r2_okf_loose.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2/r2_okf_loose.py`, which the command used
