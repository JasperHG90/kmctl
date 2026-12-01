---
type: verdict
title: 'Verdict: audit-required-status reviewer round 2'
description: 'reviewer verdict for round 2 of audit-required-status: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-28T10:02:15+00:00'
slug: audit-required-status
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

f1 is fixed in 92bf30c6. Both workflow headers and the how-to now say the required check is the `audit` commit status: the pending workflow sets it pending, publish settles it, and a refusal leaves it pending. The fix broke nothing it touched.

## Checked

- Narrow round: I read `git diff c89fec1d 92bf30c6` and the text around it.
- `.github/workflows/knowledge-audit.yml` lines 5-13 and the starter's `knowledge-audit.yml` template header no longer say to mark the check required or that a refusal fails it. "So its check lands on the head" is now "so it audits the pull request's head commit", which is true because previous refuses any run whose commit is not the head.
- The how-to's copyable publish job now has `statuses: write`, `head: ${{ needs.previous.outputs.head }}` and `audit_result: ${{ needs.audit.result }}`, which match the starter template and action.yml's inputs. It adds no new pin line. The refusal paragraph now says the audit job fails, publish does not run and the status stays pending, which matches publish's `if` on `needs.previous.result == 'success'`.
- Tests: `uv run pytest -q tests packages/kmctl/tests/test_starter.py packages/kmctl/tests/test_action.py -k "doc or how_to or howto or starter or pr_audit or knowledge_audit"` gave 102 passed. As the briefing asked, I did not rerun the full stamp; the briefing reports it green at 9e00717e.
- No checklist lines were printed for this round.

## Findings

- f1: resolved in 92bf30c6. See the header lines in `.github/workflows/knowledge-audit.yml` and the starter template, and the how-to's "Run it once the pull request is ready" and refusal paragraphs.
