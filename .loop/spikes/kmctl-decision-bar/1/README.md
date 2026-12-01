---
type: spike
title: Spike kmctl-decision-bar/1
description: how many of the 30 hidden decisions labelled positive in .okf/prototypes/decision-gaps are choices code, a test or a lint already enforces, so the new decision bar would label them not a decision?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T11:53:07+00:00'
slug: kmctl-decision-bar
n: 1
outcome_written: true
---

# Spike kmctl-decision-bar/1

how many of the 30 hidden decisions labelled positive in .okf/prototypes/decision-gaps are choices code, a test or a lint already enforces, so the new decision bar would label them not a decision?

The command exited 0:

```
python3 /tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-decision-bar/bar_labels.py .
```

## Outcome

Of the 30 hidden decisions, the new bar's "no code or lint already enforces it" clause relabels 1 as not a decision (ADR 0033: the choice is itself a lint, kmctl check failing on a missing link). That is far under the threshold of 10 (a third).
None was enforced before its unit: all 30 units changed code outside `.okf/` and `.loop/`. 21 are partly pinned by a test at HEAD, but those tests were added with the choice and do not hold its reason or the rejected option. 8 have no pinning test at all.
This rules out a contradiction between the labelled set and clause 2, so it settles risk 1: O3 needs a wording change and an eval rerun, not relabelling.
Limits: Claude (Opus 5.5) wrote the labels from each ADR's description and test names, not the operator. Under the bar's first clause, 14 of 30 units are kmctl product behaviour rather than how the team builds software. If "builds software" is read narrowly to exclude product design, that is a separate risk this spike did not test.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/bar_labels.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-decision-bar/bar_labels.py`, which the command used
