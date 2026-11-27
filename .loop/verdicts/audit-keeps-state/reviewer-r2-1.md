---
type: verdict
title: 'Verdict: audit-keeps-state reviewer round 2'
description: 'reviewer verdict for round 2 of audit-keeps-state: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-27T19:28:28+00:00'
slug: audit-keeps-state
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

All seven round-1 findings are fixed in 8f011ce5, and each fix has a test that would fail without it. None of the fixes broke anything it touched. Pass.

## Checked

- Read `git diff 56b72b6c 8f011ce5`, which changes only action/agent.py and tests/test_agent.py, plus the code around each change.
- Ran `uv run pytest -q tests/test_agent.py`: 63 passed. As briefed, I did not rerun the full stamp; the briefing reports it green at 412baf92.
- Grepped action.yml, the how-to and ADR 0060 for any claim that previous exits 1 or fails the audit. There is none, and the previous subcommand's help now says exit code 0.
- A download that dies halfway and leaves a partial report.json is still safe: load_previous reads it, gets a ValueError and ignores it.

## Findings

- f1: resolved. Any GhFailed in previous now returns 0 with "starting without a previous report", and the help text matches. test_previous_starts_fresh_when_gh_fails uses a gh that exits 4 and checks for exit 0, no output folder, and the note.
- f2: resolved. `Finding._blank_is_none` turns "" and blank strings into None before validation, so the validator and render now agree. test_blank_earlier_counts_as_new checks the send-back on the unchanged page.
- f3: resolved. state_problems has three new rules: an id both kept and fixed, an id kept twice, and an id fixed twice. One test asserts all three messages.
- f4: resolved. previous uses `findall(...)[-1]`. The test puts an earlier run link in the body and asserts that run 222, the last link, is the one downloaded.
- f5: resolved. The touched set now starts from every changed file that is_page accepts. The test asserts a changed decisions/index.md is in it.
- f6: resolved. The comment moved back above REPORT.
- f7: resolved. The empty-scope summary counts the earlier findings that were not rechecked and appends the ignore note. A test asserts this.

## Notes

The rule against keeping one earlier id twice means a model that splits one earlier finding into two now gets sent back. That fits "answered by id" and costs one retry at most.
