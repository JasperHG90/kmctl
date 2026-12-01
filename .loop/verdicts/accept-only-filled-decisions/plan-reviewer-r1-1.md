---
type: verdict
title: 'Verdict: accept-only-filled-decisions plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of accept-only-filled-decisions: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T08:51:54+00:00'
slug: accept-only-filled-decisions
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The plan's approach holds: `accepted_text` is the one function all three
accept routes reach, and the unfilled definition flags none of the 75
records on main. Three premises need fixing before building. The MCP dialog
comes before `accepted_text`, so the guard there cannot stop it (p1). The
suggest job's comment mark decides whether a filled draft ever gets its
suggestion (p2). And a check error on every stable record would break
consumer CI on upgrade, with no fix that keeps accepted text unchanged (p3).
None needs a rethink; each is a revision.

## Checked

- `accepted_text` callers: `accept()` in `accept.py` (used by the CLI verb
  via `kmctl/__init__.py` and by the MCP tool via `accept_decision`) and
  `suggest` in `action/agent.py:1804`. No other caller outside tests.
- MCP `accept` tool (`mcp_server.py:343`): `answer` is
  `Resolve(_ask)`, so `_ask` builds the dialog before the body runs;
  `_ask` reads the record and checks only status, then `accept_decision`
  runs after Accept.
- `suggest` today: a `ConceptError` from `accepted_text` prints to stderr
  and posts nothing; `has_current` (`agent.py:1663`) treats any bot comment
  starting with the mark as current, file comments always.
- Definition against `.okf/decisions/` (75 records plus index.md): no
  Context, Decision or Consequences section is empty after stripping HTML
  comments; 7 records have no Consequences section at all, which the
  definition (an empty section, not a missing one) leaves alone. No
  uppercase TODO, TBD or FIXME anywhere. Section names like Correction,
  Amended, Corrections and Supersedes fall outside the three checked
  sections.
- `checks.py` docstring: decision-length applies only to records a change
  adds; `--no-drafts` with `--base` fails only drafts the branch adds;
  `check_rewrites` warns when an accepted record's text changes.
- Template (`concepts._body`): sections hold only HTML comments, matching
  the plan's empty-section form; the guide text holds no TODO.

## Findings

- p1: the MCP dialog runs in `_ask` before `accepted_text`; the plan needs
  a standalone unfilled test called from `_ask` too.
- p2: the unfilled comment's mark and `has_current` decide whether a filled
  draft later gets its suggestion; the plan does not say.
- p3: decision-unfilled as an error on old stable records breaks consumer CI
  on upgrade and asks for an edit to accepted text; scope it like
  decision-length.

## Notes

Six records (0036, 0037, 0038, 0040, 0041, 0043) hold lowercase `todo` as
the name of a `kmctl audit` verb, some in code spans that wrap across lines
(0038: "`claims\n  todo`"). A case-sensitive match is safe; a
case-insensitive or line-by-line code-span match would flag them. Row r3's
`uv run kmctl check` catches that at build time, so it is not a finding.
