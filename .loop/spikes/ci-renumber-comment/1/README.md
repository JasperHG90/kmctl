---
type: spike
title: Spike ci-renumber-comment/1
description: on the pull request merge checkout, does decision_renumbers name the added decision record at the same path diff_ranges keys for a file comment?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T20:49:28+00:00'
slug: ci-renumber-comment
n: 1
outcome_written: true
---

# Spike ci-renumber-comment/1

on the pull request merge checkout, does decision_renumbers name the added decision record at the same path diff_ranges keys for a file comment?

The command exited 0:

```
uv run --project /tmp/claude-1000/-home-vscode-workspace/2e791a0a-3ee9-48d3-b4b0-14293f1ad0cb/scratchpad/spike-ci/kmctl python /tmp/claude-1000/-home-vscode-workspace/2e791a0a-3ee9-48d3-b4b0-14293f1ad0cb/scratchpad/spike-ci/spike.py
```

## Outcome

On a throwaway repo built like GitHub's pull_request checkout (detached origin/main, `git merge --no-ff` of the PR head, where main added 0002-main after the PR added 0002-pr), `decision_renumbers(root, "origin/main")` from land/fix-renumbers-clash (f5011f4d) returned exactly one move, `decisions/0002-pr` -> `decisions/0003-pr`.
agent.py's `diff_ranges(repo, merge-base(head, origin/main), head)`, with head the PR head SHA as suggest gets it, keyed only `.okf/decisions/0002-pr.md` (hunk 1-8), which is `.okf/{old}.md`; the base's 0002-main is not a key.
This rules out a path mismatch between the two on the merge checkout. GitHub accepting a file comment on an added record was not called live: suggest already posts `subject_type: file` comments on added drafts (agent.py `file_comment_body`, ~line 1986) and tests/test_agent.py covers it (e.g. test_suggest_comments_on_the_file_when_an_added_draft_s_lines_are_outside_the_diff).
Settles R1. Limit: one clash, no renames, records with minimal content.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/2e791a0a-3ee9-48d3-b4b0-14293f1ad0cb/scratchpad/spike-ci/spike.py`, which the command used
