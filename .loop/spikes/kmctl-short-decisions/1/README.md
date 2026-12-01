---
type: spike
title: Spike kmctl-short-decisions/1
description: can real decision records be rewritten into the short shape (one "We chose X over Y because Z" sentence, 3 context sentences, 3 bullets) within 400 body words without losing the choice, the rejected option and the reason?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T12:59:23+00:00'
slug: kmctl-short-decisions
n: 1
outcome_written: true
---

# Spike kmctl-short-decisions/1

can real decision records be rewritten into the short shape (one "We chose X over Y because Z" sentence, 3 context sentences, 3 bullets) within 400 body words without losing the choice, the rejected option and the reason?

The command exited 0:

```
python3 /tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/check_shape.py /tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites
```

## Outcome

10 records rewritten into the shape (3 short: 0005, 0007, 0009; 4 near the median: 0023, 0042, 0051, 0059; 3 long: 0043, 0057, 0014) all fit 400 body words (max 234, for 0057 from 1,150) and 7 of 10 fit 200 (0051 at 204, 0014 at 211, 0057 at 234 do not); all 10 Decision sentences parse as "We chose X over Y because Z" with X, Y and Z present, and all keep Context at 3 sentences or fewer and 3 bullets.
This rules out "most records cannot fit 400 without a prototype": only 0014 needed a new link (its APM findings to spike:apm-only-install); 0042 and 0057 moved rule detail to "the pull request".
The real loss is extra rejected options: 7 of 10 dropped at least one (0014 dropped 3, 0042, 0043, 0051 and 0057 dropped 2), since one Decision sentence names only one rejected option.
Limits: one writer, judged by the writer; the X/Y/Z check is a regex, not a reader test. "## Amended" sections (four in 0043) count under the plan's rule, which excludes only "## Correction".
Settles risk 1: yes for the 400 cap and for keeping the choice, one rejected option and the reason; the plan may want room for a one-line "Also rejected" if other rejected options matter.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/check_shape.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/check_shape.py`, which the command used
- `files/0005.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0005.md`, which the command used
- `files/0007.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0007.md`, which the command used
- `files/0009.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0009.md`, which the command used
- `files/0014.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0014.md`, which the command used
- `files/0023.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0023.md`, which the command used
- `files/0042.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0042.md`, which the command used
- `files/0043.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0043.md`, which the command used
- `files/0051.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0051.md`, which the command used
- `files/0057.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0057.md`, which the command used
- `files/0059.md.txt`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/spike-short/rewrites/0059.md`, which the command used
