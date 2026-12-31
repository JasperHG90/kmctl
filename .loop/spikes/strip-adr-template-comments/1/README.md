---
type: spike
title: Spike strip-adr-template-comments/1
description: can the CI action's Commit suggestion carry HTML comment removals spread through a decision record's body, so applying its parts gives the comment-stripped accepted_text?
tags:
- spike
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T11:07:01+00:00'
slug: strip-adr-template-comments
n: 1
outcome_written: true
---

# Spike strip-adr-template-comments/1

can the CI action's Commit suggestion carry HTML comment removals spread through a decision record's body, so applying its parts gives the comment-stripped accepted_text?

The command exited 0:

```
uv run python /tmp/claude-1000/s/278085935816/scratchpad/spike-r1/suggest_strip.py
```

## Outcome

Ran the real `diff_hunks`, `changed_lines`, `edits`, `clean` and `shown` from `action/agent.py` on a filled `new_concept` decision (10 template comments) in a scratch git repo. A regex stood in for the planned stripping in `accepted_text`, and the script copied `suggest()`'s choice of what to post.
- (a) A record the PR adds whole (hunk 1-67): one clean suggestion over lines 9-67 (39 lines). Applied, it equals the stripped accepted text byte for byte, with 0 comments left. Removals spread through the body cause no trouble here, because `changed_lines` takes one range from the status line to the last comment and the diff shows all of it.
- (b) A draft already on the base, PR edits one body sentence: 12 edits, most outside the hunks, so the action posts nothing (same as today, where the status line is not shown either).
- (b2) The same, plus an edit that makes the diff show the status line: today it posts one clean suggestion; with stripping it falls back to the `split_fallback_body` file comment naming `kmctl accept`. The path is not new, but the change sends more on-base drafts down it, and only an author who runs `kmctl accept` gets the stripped bytes. No path posts a suggestion that writes different bytes.
Settles R1 for added records (the main case). For drafts already on the base, the suggestion moves to the existing fallback, and O2's test should cover that. Limits: one record, one comment-stripping regex, GitHub's own apply simulated bottom-up by line number.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/suggest_strip.py`: a copy of `/tmp/claude-1000/s/278085935816/scratchpad/spike-r1/suggest_strip.py`, which the command used
