---
type: spike
title: Spike kmctl-decision-quality/1
description: does a no-tools claude -p sonnet call, given the okf-bundle rule, kmctl init CLAUDE.md, briefing and decision template, write parseable decision records like the ADRs real agents added, on 5 hidden positives and 2 negatives from decision-gaps?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:18:19+00:00'
slug: kmctl-decision-quality
n: 1
outcome_written: true
---

# Spike kmctl-decision-quality/1

does a no-tools claude -p sonnet call, given the okf-bundle rule, kmctl init CLAUDE.md, briefing and decision template, write parseable decision records like the ADRs real agents added, on 5 hidden positives and 2 negatives from decision-gaps?

The command exited 0:

```
/home/vscode/workspace/.venv/bin/python /tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-quality/writer_spike.py .
```

## Outcome

All 7 no-tools `claude -p --model sonnet` calls returned a parseable JSON list. The writer wrote records on all 5 hidden positives and none on the 2 negatives: 7 records against the 5 real ADRs (audit-any-provider got 3 where the real merge added 1; the other four got 1 each, with titles that match the hidden ADR's choice).
Median body length was 262 words against 461 for the real ADRs (0.57x, inside the 2x bar). Every record ran shorter than its real ADR. A call cost $0.053 on average ($0.37 for 7), with a median of 9.4 s; the prompt was about 2,900 words.
This rules out a writer that always or never writes, or whose output will not parse. It settles risk 1 for the plan's purposes. Limits: only 7 units. The writer saw file lists and plan intent, not diffs, as judge.py does. The real ADRs were written under older rules, so "shorter" may be today's rules at work, not a gap.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/writer_spike.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-quality/writer_spike.py`, which the command used
