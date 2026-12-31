---
type: spike
title: Spike ci-skip-accept-only/1
description: accepted_text rebuilds accept commit 49d58bbb byte for byte
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T11:47:03+00:00'
slug: ci-skip-accept-only
n: 1
outcome_written: true
---

# Spike ci-skip-accept-only/1

accepted_text rebuilds accept commit 49d58bbb byte for byte

The command exited 0:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/accept_spike.py 49d58bbb
```

## Outcome

accepted_text(parent text, by, at) equals commit 49d58bbb's accepted ADR 0077 byte for byte, with by and at read from the verified entry the commit added. The script can compare against it exactly. R1 settled.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
