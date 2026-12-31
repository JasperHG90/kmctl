---
type: spike
title: Spike apm-039-compat/12
description: does apm uninstall of kmctl then an APM 0.39.3 install of the script-hook package, over a 0.33.0 kmctl v1.0.0 install, leave exactly one kmctl hook in Claude Code and Antigravity, no stale okf Stop entries, and succeed in -g scope?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T09:36:45+00:00'
slug: apm-039-compat
n: 12
outcome_written: true
---

# Spike apm-039-compat/12

does apm uninstall of kmctl then an APM 0.39.3 install of the script-hook package, over a 0.33.0 kmctl v1.0.0 install, leave exactly one kmctl hook in Claude Code and Antigravity, no stale okf Stop entries, and succeed in -g scope?

The command exited 1:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6b/probe.py
```

## Outcome

Uninstall-then-install works, with one catch: the uninstall has to run with APM 0.33.0, because 0.39.3 refuses it. Base: kmctl v1.0.0 installed with 0.33.0 for [claude, antigravity], which left 1 inline kmctl hook in each harness and okf Stop `.agents/hooks/okf-skills/...` in `.agents/hooks.json`.
- A1, project, `apm uninstall github.com/JasperHG90/kmctl/packages/kmctl/apm` with 0.39.3: **refused** (exit 1, nothing removed), because three `.agents/rules/*.md` files are "edited since APM deployed it; kept even with --trust-lockfile". APM 0.33.0 wrote them that way itself; nobody edited them. The 0.39.3 install that followed (lockfile still in place) still came out clean: 1 script kmctl hook in `.claude/settings.json`, 1 in `.agents/hooks.json`, and okf Stop only `./hooks/okf-skills/...`. This contradicts the earlier probe's note that Antigravity keeps old entries when the lockfile is kept.
- A2, project, uninstall with 0.33.0 (exit 0): no hooks left in either file. Then a 0.39.3 install (exit 0) left 1 script kmctl hook in Claude, 1 in Antigravity, and okf Stop only `./hooks/okf-skills/...`. Clean.
- B, `-g` claude, uninstall with 0.39.3 (exit 0) removed everything. Then `apm install -g <pkg>` (exit 0) left 1 script hook (`sh "$HOME/.claude/hooks/claude/kmctl-briefing.sh"`). Clean, with no "Cannot switch" failure. But 0.39.3 parked okf as a native plugin ("skills: selection cannot be honored"), so `-g` gets no loose okf skills or Stop hook. That is a separate risk from R6. The real /home/vscode/.claude/settings.json stayed at 0 kmctl lines, before and after.
- Settles R6 only if the switch says: project scope, uninstall with 0.33.0, then install with 0.39.3; `-g`, uninstall then install with 0.39.3. Limits: the patched package was a local path, not a git tag, and `kmctl init` was not run.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r6b/probe.py`, which the command used
