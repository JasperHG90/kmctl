---
type: spike
title: Spike apm-039-compat/6
description: with CLAUDE_CONFIG_DIR different from $HOME/.claude, does apm install -g --target claude (0.39.3) write a SessionStart hook command that reaches the deployed kmctl-briefing.sh?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T08:38:41+00:00'
slug: apm-039-compat
n: 6
outcome_written: true
---

# Spike apm-039-compat/6

with CLAUDE_CONFIG_DIR different from $HOME/.claude, does apm install -g --target claude (0.39.3) write a SessionStart hook command that reaches the deployed kmctl-briefing.sh?

The command exited 0:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r5/probe.py
```

## Outcome

With HOME and CLAUDE_CONFIG_DIR pointing at two different scratch folders, `apm install -g --target claude` (0.39.3) exited 0 and wrote everything to CLAUDE_CONFIG_DIR: `cfg/settings.json`, the script at `cfg/hooks/claude/kmctl-briefing.sh` (with apm.yml beside it), and `cfg/apm-hooks.json`. Nothing went to `$HOME/.claude`; HOME got only APM's own state (`~/.apm`, `~/.cache/apm`).
- The hook command is an absolute path, `sh "<CLAUDE_CONFIG_DIR>/hooks/claude/kmctl-briefing.sh"`, not `$HOME/.claude/...`. Run with the same HOME and CLAUDE_CONFIG_DIR, it exited 0 and printed the script's marker. So APM writes `$HOME/.claude` only when the config dir is the default (spike 5), and a literal path otherwise. Rewriting it to `${CLAUDE_CONFIG_DIR}` is not needed.
- This settles R5: the risk does not hold. The real ~/.claude/settings.json was untouched (0 kmctl-briefing lines).
- Limits: local-path dependency only, one run. The literal path breaks if the user later moves CLAUDE_CONFIG_DIR without reinstalling.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r5/probe.py`, which the command used
