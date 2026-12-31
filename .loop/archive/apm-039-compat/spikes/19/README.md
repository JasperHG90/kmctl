---
type: spike
title: Spike apm-039-compat/19
description: does uninstalling kmctl v1.0.0 with APM 0.33.0, then installing the patched package (okf as four skill folders, script hooks) with 0.39.3, leave one script kmctl hook per harness and okf as four skills, in both project and -g scope?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T10:02:06+00:00'
slug: apm-039-compat
n: 19
outcome_written: true
---

# Spike apm-039-compat/19

does uninstalling kmctl v1.0.0 with APM 0.33.0, then installing the patched package (okf as four skill folders, script hooks) with 0.39.3, leave one script kmctl hook per harness and okf as four skills, in both project and -g scope?

The command exited 0:

```
python3 /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6d/probe.py /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6d
```

## Outcome

Both scopes come out clean with one switch: `apm uninstall [-g] github.com/JasperHG90/kmctl/packages/kmctl/apm` with APM 0.33.0 (exit 0 both), then the patched package (okf as four skill folders, script hooks) installed with 0.39.3 (exit 0 both).
A (project, [claude, antigravity]): 1 kmctl SessionStart handler per harness, script form (`sh "${CLAUDE_PROJECT_DIR}/.claude/hooks/claude/kmctl-briefing.sh"`; Antigravity under `apm`: `sh "./hooks/antigravity/kmctl-briefing.sh"`, script at `.agents/hooks/antigravity/`), 0 okf Stop handlers, okf/validate/backfill/visualize in `.claude/skills/` and `.agents/skills/`, no `.agents/plugins/`, no enabledPlugins. B (`-g`, claude): 1 script kmctl handler (`sh "$HOME/.claude/hooks/claude/kmctl-briefing.sh"`), 0 okf Stop, the four skills in the config dir's skills/, no enabledPlugins.
What the 0.33.0 uninstall left: A, `.claude/settings.json` and `.agents/hooks.json` as `{}`, `.agents/mcp_config.json`, apm.yml with `apm: []`, empty apm_modules, and no apm.lock.yaml (it removed the lockfile, which is why spike 18's "no trustworthy baseline" errors do not come back). B, `settings.json` as `{}`, `.claude.json`, and `~/.apm/` with apm.yml, config.json and a lifecycle lock. No kmctl or okf files or hook entries remained.
This settles R6 for the uninstall-with-0.33.0 switch. Limits: the patched package was a local path, not a git tag; the Antigravity hook path is relative (`./hooks/...`), and this spike did not check which directory Antigravity runs it from. The real /home/vscode/.claude/settings.json had 0 kmctl lines before and after, bytes unchanged.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6d/probe.py`, which the command used
