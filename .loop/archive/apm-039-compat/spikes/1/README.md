---
type: spike
title: Spike apm-039-compat/1
description: can APM 0.39.3 apm install --allow-insecure fetch a subfolder package at a tag from the tests githttp.py smart-HTTP fixture server?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T08:33:19+00:00'
slug: apm-039-compat
n: 1
outcome_written: true
---

# Spike apm-039-compat/1

can APM 0.39.3 apm install --allow-insecure fetch a subfolder package at a tag from the tests githttp.py smart-HTTP fixture server?

The command exited 1:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r3/probe.py
```

## Outcome

Probe error, not evidence: the served URL was `http://127.0.0.1:PORT/probe.git` with no owner segment, and APM 0.39.3 rejected apm.yml before any fetch ("Invalid repository path: expected at least 'user/repo', got 'probe'").
The tests already serve `/o/kmctl.git` (conftest.py) for this reason, so this says nothing about R3. See run 3, which uses the owner/repo URL.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r3/probe.py`, which the command used
