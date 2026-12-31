---
type: spike
title: Spike fix-renumbers-clash/1
description: does the kmctl mv call that check --base names for a decision number clash finish the renumber (title, links, ADR text) so check --base passes, before and after merging main?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T19:53:48+00:00'
slug: fix-renumbers-clash
n: 1
outcome_written: true
---

# Spike fix-renumbers-clash/1

does the kmctl mv call that check --base names for a decision number clash finish the renumber (title, links, ADR text) so check --base passes, before and after merging main?

The command exited 0:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/2e791a0a-3ee9-48d3-b4b0-14293f1ad0cb/scratchpad/spike-r1/spike_r1.py
```

## Outcome

Exit 0: in a throwaway repo (kmctl init; main adds 0002-pick-alpha, a branch split before it adds 0002-pick-beta and a practice linking `[ADR 0002](../decisions/0002-pick-beta.md)`), `kmctl check --base main` named exactly one mv call in both cases, `decisions/0002-pick-beta` to `decisions/0003-pick-beta`.
Case A (before merge) and case B (after merging main, both 0002 files in one tree, no merge conflict): `kmctl.mv.mv` accepted the move, renamed the file, set its title and heading to ADR 0003, rewrote the practice link to `[ADR 0003](../decisions/0003-pick-beta.md)` and the index entry, and left 0002-pick-alpha alone; `kmctl check --base main` then exited 0 with no findings.
This settles R1: the move `_check_decisions` names is one `mv` accepts and finishes, with no clash or broken link left.
Limits: one clash, one link, a fresh bundle. In case B, `Moved.mentions` lists 0002-pick-alpha's own title, heading and index line as "ADR 0002" leftovers; they are correct and must not be shown as things to fix.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_r1.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/2e791a0a-3ee9-48d3-b4b0-14293f1ad0cb/scratchpad/spike-r1/spike_r1.py`, which the command used
