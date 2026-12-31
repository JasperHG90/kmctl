---
type: verdict
title: 'Verdict: audit-keeps-state reviewer round 1'
description: 'reviewer verdict for round 1 of audit-keeps-state: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-27T19:21:47+00:00'
slug: audit-keeps-state
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The core works: `run --previous/--head`, the `previous` subcommand, load_previous, pages_touched, the delta line, and the action and workflow wiring match the plan, and the eval-row tests assert their `fails_when`. Two blocking defects remain. A failing `previous` job now skips the whole audit (f1). And an empty-string `earlier` slips past the unchanged-page rule, which is the check this ticket exists to add (f2). There are also smaller validator gaps and a run-link match that is too loose.

## Checked

- Read the whole diff against main (56b72b6c) and the changed regions of action/agent.py, action.yml, both workflows, the how-to, ADR 0012 and ADR 0060, release.py and every test file.
- Gates: as briefed, I did not rerun the full `loopctl gate stamp` (the stamp at a85c0b7d is green per the briefing). I ran the eval-row tests: `uv run pytest tests/test_agent.py -k "previous or validator or delta or renders_as_before"` plus the r8, r9 and r10 test ids, and got 13 passed.
- Eval rows r1 to r11: each test asserts its row. r2 checks the retry text and the fixed_titles. r3 checks the send-back on other.md, no send-back on run-it.md, and the final findings. r4 is parametrised over an empty commit and a missing one, and checks the prompt, stderr and summary. r5 checks commit, previous_commit, fixed, the delta line, "Fixed:" and the mark. r7 uses a fake gh. r8 and r10 run the bash steps with stub binaries, with and without the file. r11 renders the starter. r12 (grep) holds on the docs and ADR 0060's last Correction.
- I probed state_problems and render directly to confirm f2 and f3.
- Bash under -e: `[ -f ... ] && args+=` is never the last command, so a missing file does not fail the step. download-artifact with continue-on-error covers a missing previous-report. upload-artifact with if-no-files-found: ignore covers a missing folder. Same-run download needs no token. GH_REPO is set wherever `previous` runs, which `{owner}/{repo}` and `gh run download` need, since the starter's previous job has no checkout. The working directory "." exists without a checkout.
- Force push: has_commit gates the previous commit (and also stops a commit string that starts with "-" from reaching git diff), so an old head that is gone is ignored with a note. A rerun of the same run reads its own earlier attempt's report, which is the intended behaviour.
- release.py: the how-to's four `uses:` lines, its uv line, the README line and the tutorial line make 7, and test_release asserts 7. `set` refuses on a mismatch, so the release workflow stays safe. ADR 0012's Correction is accurate.
- Docs: the how-to paragraph, the action.yml descriptions and ADR 0060's Correction match the code.

## Findings

- f1: `previous` exits 1 when listing comments fails. `audit` needs `previous` and has no guard, so the audit is skipped. Fix this in one place: have `previous` start without a report on any gh failure (exit 0 with a note, as it already does for a failed download), and update its help and exit codes. Or give audit an explicit `if:` that tolerates a failed previous job, in all three workflow copies.
- f2: Treat a falsy `earlier` as None, both in the validator and in render's count, and add a test with `earlier: ""` on an unchanged page.
- f3: Send back a report whose fixed ids overlap the carried ones, and dedupe fixed.
- f4: Anchor RUN_LINK to the link line publish writes.
- f5: Add each changed file that is_page accepts to the touched set.
- f6: Move the `#:` comment back above REPORT.
- f7: On the empty-scope path, append the note to the summary. Consider carrying previous_commit and fixed_titles so the comment says what went away.

## Notes

No checklist lines were printed for this round. The plan lists action/prompt.md among O1's touches, but the earlier-findings instructions live in earlier_text, which the code appends to the prompt. That works.
