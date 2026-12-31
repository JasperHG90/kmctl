---
type: verdict
title: 'Verdict: kmctl-accept-by-suggestion reviewer round 2'
description: 'reviewer verdict for round 2 of kmctl-accept-by-suggestion: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T20:33:16+00:00'
slug: kmctl-accept-by-suggestion
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

f1 is fixed. The suggestion comment now says it is for the pull request's
author by login, that it records them as the person who accepted, and that
only they should click Commit suggestion. The how-to and ADR 0072 say the
same. Nothing the fix touched broke. Label: pass.

## Checked

- Gate: re-ran `loopctl gate stamp` from the worktree. lint, format, tests,
  integration and eval rows r1, r2, r3, r4 and r6 pass:
  "stamp green: 7d40defdaf162db45fc88399fadd95b8053264ceba4ab094ca152cd878bfb430",
  which matches the fingerprint the round is bound to.
- `uv run pytest -q tests/test_agent.py packages/kmctl/tests/test_action.py -k suggest`:
  12 passed. `uv run kmctl check`: all checks passed.
- `action/agent.py` `suggestion_body` (1700-1719): strips `human:` from `by`
  to get the login, names it in plain text (no @-mention), says the
  suggestion records them as the person who accepted (`by` quoted), and
  "only <login> should click **Commit suggestion**". The old "If you stand
  behind it ... accept it as" line is gone. The suggestion block and its
  only caller (1815) are unchanged, so the r4 byte-for-byte tests still
  hold.
- `tests/test_agent.py::test_suggest_comment_is_addressed_to_the_author_alone`
  asserts the "for ada, the pull request's author" and "only ada should
  click" text and that the old invitation is absent. It fails if the fix is
  reverted.
- Docs: step 2 of `docs/how-to/accept-or-drop-draft-decisions-before-review.md`
  says only the author should commit it and why. ADR 0072's suggest
  Consequence says the suggestion is addressed to the author alone. Both
  agree with the code and with ADR 0068.
- The file-comment body still says "if you stand behind it, accept it from
  a checkout with kmctl decision accept". That is right: the CLI records
  whoever runs it, so it cannot put someone else's name on a yes. The spike
  script under `.okf/prototypes/accept-by-suggestion/` keeps the old text,
  which is fine for a dated prototype.

## Findings

- f1: resolved. `action/agent.py:1700-1719`, the new test at
  `tests/test_agent.py` (`test_suggest_comment_is_addressed_to_the_author_alone`),
  the how-to's step 2 and ADR 0072's Consequences all address the
  suggestion to the author alone.
