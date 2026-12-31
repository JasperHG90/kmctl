---
type: spike
title: Spike apm-039-compat/8
description: does the one-time switch to APM 0.39.3 (delete apm.lock.yaml, reinstall over a 0.33.0 kmctl v1.0.0 install) leave the old inline kmctl SessionStart hook in Claude Code settings.json next to the new script hook, in project and -g scope?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T09:33:00+00:00'
slug: apm-039-compat
n: 8
outcome_written: true
---

# Spike apm-039-compat/8

does the one-time switch to APM 0.39.3 (delete apm.lock.yaml, reinstall over a 0.33.0 kmctl v1.0.0 install) leave the old inline kmctl SessionStart hook in Claude Code settings.json next to the new script hook, in project and -g scope?

The command exited 1:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6/probe.py
```

## Outcome

The risk is real, in project scope. The base was kmctl v1.0.0 installed with APM 0.33.0 for [claude], which left 1 inline hook (`kmctl briefing ||`). Then apm.yml was pointed at a patched copy of origin/main (script hook, okf `skills: ["*"]`) and reinstalled with 0.39.3:
- Project, `apm.lock.yaml` and `apm_modules/` deleted (the documented switch): **2** kmctl SessionStart handlers in `.claude/settings.json`, the new `sh "${CLAUDE_PROJECT_DIR}/.claude/hooks/claude/kmctl-briefing.sh"` and the old inline one. Doctor's exactly-one check fails, and the briefing runs twice.
- Project, lockfile kept: **1** handler, the script one. 0.39.3 replaced the hook it had a lock record for. For Claude Code this is the reverse of the Antigravity finding in the plan's Intent, so no single lockfile choice gives a clean result in both harnesses without a cleanup step.
- User scope (`-g`, scratch HOME and CLAUDE_CONFIG_DIR, `~/.apm/apm.lock.yaml` and `apm_modules/` deleted): the 0.39.3 install **failed** (exit 1), with "Cannot switch scaccogatto/okf-skills to a native plugin. Hook settings were preserved", and it rolled back. Settings kept only the old inline hook (1 handler). So in `-g` scope the switch does not finish at all, and `skills: ["*"]` did not keep okf loose there. A fresh `-g` install with no 0.33.0 history was not tested.
- Limits: the patched package was a local path, not a git tag, and `kmctl init` was not run after the install. The real /home/vscode/.claude/settings.json was unchanged (0 kmctl lines before and after).

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6/probe.py`, which the command used
