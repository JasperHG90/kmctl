---
type: spike
title: Spike apm-039-compat/17
description: Does APM 0.33.0 install okf-skills' four skill folders as pinned folder dependencies, so the folder approach keeps 0.33.0 as the lowest APM release?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T09:57:36+00:00'
slug: apm-039-compat
n: 17
outcome_written: true
---

# Spike apm-039-compat/17

Does APM 0.33.0 install okf-skills' four skill folders as pinned folder dependencies, so the folder approach keeps 0.33.0 as the lowest APM release?

The command exited 0:

```
sh -c cd /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/okfvirt033b && git init -q && printf 'name: p\nversion: 0.0.1\ntargets: [claude, antigravity]\ndependencies:\n  apm:\n    - /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/okfvirt/pkg\n' > apm.yml && uvx --from apm-cli==0.33.0 apm install --target claude,antigravity && ls .claude/skills .agents/skills && for s in okf validate backfill visualize; do test -f .claude/skills/$s/SKILL.md && test -f .agents/skills/$s/SKILL.md || exit 1; done && echo PASS all four okf skills in both harnesses under 0.33.0
```

## Outcome

APM 0.33.0 installed okf-skills' four skill folders (scaccogatto/okf-skills/skills/{okf,validate,backfill,visualize}#a8b96420, via a local wrapper package) to .claude/skills/ and .agents/skills/ at project scope. So declaring okf as its four folders does not raise the lowest APM release: 0.33.0 still works, unlike skills: ["*"], which needs 0.39.0 (spike 7). Limit: project scope only under 0.33.0.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
