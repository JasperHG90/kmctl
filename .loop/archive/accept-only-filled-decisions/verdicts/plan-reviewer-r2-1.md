---
type: verdict
title: 'Verdict: accept-only-filled-decisions plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of accept-only-filled-decisions: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T08:54:15+00:00'
slug: accept-only-filled-decisions
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

All three round-1 findings are settled by the revision, and no new risk
could break the plan. Pass.

## Checked

- p1: `_ask` (`mcp_server.py:308`) reads the record via `_record_text` and
  raises `ToolError` for a non-draft before building the `Elicit`; an
  `unfilled` call there sits naturally beside the status check and stops
  the dialog. `accepted_text` still guards the CLI verb, the tool body and
  `suggest`.
- p2: `has_current` matches only bodies that start with the given mark, so
  a distinct `<!-- kmctl:unfilled <path> -->` mark cannot hide the later
  accept suggestion. Deleting or editing the bot's own review comment is
  `DELETE`/`PATCH /repos/{o}/{r}/pulls/comments/{id}`, which the suggest
  job's `pull-requests: write` token allows (`ci.yml` suggest job). Posting
  needs the path in the diff, which holds: `suggest` only walks records in
  `diff_ranges`, and a file comment (`subject_type: file`) is always
  allowed there.
- p3: the `checks.py` docstring defines "new" for decision-length as added
  since the branch split from `--base` (else untracked or added since
  HEAD), and `action/knowledge-ci.sh` passes `--base origin/$GITHUB_BASE_REF`
  on every pull request, so the same scope works in CI.
- Problems, Goals, Outcomes match the prose: one cause (P1); O1 carries
  `unfilled` and ships alone; O2 and O3 both need O1's function; touches
  cover the files the prose names.

## Findings

- p1: resolved; `_ask` calls `unfilled` before the dialog.
- p2: resolved; the unfilled comment has its own mark and is deleted once filled.
- p3: resolved; decision-unfilled has decision-length's scope.

## Notes

- In `suggest`, `has_current(accept mark)` runs before `accepted_text`. A
  draft that got a Commit suggestion while filled, then gained a TODO on a
  line the suggestion does not cover, keeps a current suggestion and gets
  no unfilled comment. Committing it would accept an unfilled record, but
  the knowledge job's `kmctl check --base` then fails it as an added
  record (O3), so the guard still holds at CI. The builder may want to run
  `unfilled` before `has_current` and remove or outdate the stale accept
  comment; worth a test either way.
- An unfilled line comment can go outdated; the later "filled" run must
  find the unfilled comment by mark regardless of `line`, not through
  `has_current`'s current-only test, or it will not be deleted.
