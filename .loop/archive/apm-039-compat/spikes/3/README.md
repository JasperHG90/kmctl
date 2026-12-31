---
type: spike
title: Spike apm-039-compat/3
description: can APM 0.39.3 apm install --allow-insecure fetch a subfolder package at a tag from the tests githttp.py smart-HTTP fixture server (owner/repo URL as in conftest)?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T08:33:21+00:00'
slug: apm-039-compat
n: 3
outcome_written: true
---

# Spike apm-039-compat/3

can APM 0.39.3 apm install --allow-insecure fetch a subfolder package at a tag from the tests githttp.py smart-HTTP fixture server (owner/repo URL as in conftest)?

The command exited 0:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r3/probe.py
```

## Outcome

APM 0.39.3 (`uvx --from apm-cli==0.39.3 apm install --allow-insecure`) installed a subfolder package (`path: apm`, `ref: v0.1.0`, `allow_insecure: true`) from `packages/kmctl/tests/fixtures/githttp.py` serving `http://127.0.0.1:PORT/o/probe.git`, the URL shape conftest.py uses: exit 0, an insecure-HTTP warning, the package resolved at its tag, and the skill deployed to `.claude/skills/probe-skill/SKILL.md`.
`--allow-insecure` keeps its name and meaning in 0.39.3 (`--allow-insecure-host` is new, for transitive http deps). The fixture needs no change, and the entry `helpers.apm_install` writes works as is.
Settles R3. Limit: a one-skill probe package with no hooks or MCP servers; it tests the fetch, not what 0.39.3 does with kmctl's own package contents.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r3/probe.py`, which the command used
