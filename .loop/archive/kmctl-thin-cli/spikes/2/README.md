---
type: spike
title: Spike kmctl-thin-cli/2
description: does APM 0.39.2 close the two Antigravity gaps kmctl plugin patch fills (no agy agents, microsoft/apm#2990; okf Stop handler path agy cannot run), what else changes from 0.33.0, and does today's patch still work on its install? (rerun of 1 with the agent search fixed)
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T12:53:54+00:00'
slug: kmctl-thin-cli
n: 2
outcome_written: true
---

# Spike kmctl-thin-cli/2

does APM 0.39.2 close the two Antigravity gaps kmctl plugin patch fills (no agy agents, microsoft/apm#2990; okf Stop handler path agy cannot run), what else changes from 0.33.0, and does today's patch still work on its install? (rerun of 1 with the agent search fixed)

The command exited 1:

```
/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-apm/apm0392.sh
```

## Outcome

APM 0.39.2 installing kmctl's released package (v0.18.0, from GitHub) for claude and antigravity, in one scratch repository. The command exited 1: both Antigravity gaps are still open.

- **Agents (microsoft/apm#2990):** APM 0.39.2 writes no agent file for Antigravity. `kmctl-auditor` goes only to `.claude/agents/`; okf's `bundle-weaver` and `event-analyzer` sit in `apm_modules/` and go nowhere. That gap still holds.
- **okf's Stop handler:** APM 0.39.2 still writes `bash ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"` into `.agents/hooks.json`, a path from the repository root. That path does not resolve from `.agents/`, where agy ran hooks in spike:apm-hands-back/3 (agy 1.4.0). This run did not start agy 1.5.20 to recheck its hook cwd, so that is inferred, not shown. That gap still holds.
- **New in 0.39.2, against a pin bump:** APM parks okf-skills for Claude Code ("it ships displayName, which APM cannot vet for Claude"). Claude gets none of okf's four skills and no okf Stop hook, which it got before. `apm audit --ci` fails `drift` and `skill-subset-consistency` straight after a clean install with no patch, on a content-hash mismatch for `packages/kmctl/apm`.
- **Today's patch still works on a 0.39.2 install.** `kmctl plugin patch` (HEAD) writes `.agents/plugins/kmctl/` with 3 agents and takes out APM's okf Stop handler. `agy plugin validate --json` (agy 1.5.20) accepts the folder: 3 agents, one warning (no `version` in `plugin.json`, so the marketplace would not list it) and one note (no logo).

Settles risk 2: moving to APM 0.39.2 closes neither gap, so the pin bump is not this ticket's. The two Antigravity steps of `plugin patch` stay, each with its drop condition. Limits: one run, project scope, okf-skills at the pinned commit, agy run only for `plugin validate`, not in a session.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/apm0392.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-apm/apm0392.sh`, which the command used
