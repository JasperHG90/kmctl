---
type: verdict
title: 'Verdict: kmctl-okf-indexes plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of kmctl-okf-indexes: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:42:52+00:00'
slug: kmctl-okf-indexes
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

Both round 1 findings are resolved. The marker is read from the body line `kmctl decision supersede` writes; all 7 deprecated records carry it. thin-cli now depends on this ticket and rewrites the `kmctl mv` hint. One fact mismatch remains: O1, a behaviour, is not safe to ship without O4. As split, O1 alone erases the superseded markers on the first commit after it lands.

## Checked

- All 7 `status: deprecated` records hold "Superseded by [ADR N](...)"; the index has 7 "(superseded by ...)" and 7 "(amended: ...)" notes (the plan drops the amended ones with the operator's agreement).
- `supersede.py:121,128`: writes the body line and appends the marker to the index entry.
- `checks.py`: `_section_concepts` already knows a prototype's README.md; the section indexes hold only a heading and entries, so no hand prose is lost. `check --fix` today calls only the docs folder generator.
- Decision titles in front matter already read "ADR NNNN: ...", so the generated link text matches today's entries.
- Siblings: accept-by-suggestion adds the same `--base` (declared); briefing-ci-explainer edits other lines of `knowledge-ci.sh`; thin-cli depends on this ticket. No outcome is duplicated or missing across the six plans.
- `loopctl plan lint`: clean; no Could-invalidate risks; eval has no rows.

## Findings

- p1 (resolved): O4 reads the superseded marker from the record's body line, so `check --fix` keeps it.
- p2 (resolved): thin-cli depends on this ticket and rewrites the `kmctl mv` hint.
- p3 (open): O1 alone erases the 7 superseded markers on the next pre-commit run. The marker belongs in O1, not in a support outcome that plan.split can leave behind.
