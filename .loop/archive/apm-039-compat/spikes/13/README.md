---
type: spike
title: Spike apm-039-compat/13
description: 'in user scope, does okf-skills without skills: install after apm approve -g as a native Claude Code plugin that claude plugin list shows enabled, from a repo and from a git worktree?'
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T09:53:26+00:00'
slug: apm-039-compat
n: 13
outcome_written: true
---

# Spike apm-039-compat/13

in user scope, does okf-skills without skills: install after apm approve -g as a native Claude Code plugin that claude plugin list shows enabled, from a repo and from a git worktree?

The command exited 1:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2n/probe.py
```

## Outcome

Same question as spike 14, first run; its stdout kept only the tail, so install 1's output was lost. Kept for its full `claude plugin list --json` listings: from both a scratch git repo and a `git worktree` of it, Claude Code 2.1.334 lists only its 5 built-in plugins and no okf, although `<cfg>/settings.json` holds `enabledPlugins {"okf@apm-u-…": true}` and an absolute directory marketplace path; `claude plugin marketplace list --json` printed `[]` (checked by hand on the same scratch state). Install 2 exited 0 with okf native at `~/.agents/plugins/okf/`; kmctl's hook and MCP servers were parked (not approved). Spike 14 is the one to cite. Real settings unchanged.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2n/probe.py`, which the command used
