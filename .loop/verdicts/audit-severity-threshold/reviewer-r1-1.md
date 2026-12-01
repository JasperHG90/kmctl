---
type: verdict
title: 'Verdict: audit-severity-threshold reviewer round 1'
description: 'reviewer verdict for round 1 of audit-severity-threshold: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-27T15:13:56+00:00'
slug: audit-severity-threshold
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan says. publish, action.yml and this repository's workflow now default to low. The rubric rates a contradicted claim high. The three pages the live run flagged are fixed, and no live page still says the default is high. Tests catch a revert of each default. One finding, not blocking: high and low in the rubric overlap, so the agent may inflate severities. Raising nits to high does not hide anything at the low threshold, so a plain wording fix is enough.

## Checked

- Gates: I did not rerun the stamp, as the briefing asked. The briefing reports it green at 36ad7158 for this tree. I ran the r1-r4 tests myself (`uv run pytest -q tests/test_agent.py` plus the r2 and r3 node ids: 41 passed), the r5, r6 and r8 shell commands from rows.json (all exit 0), `okf_validate.py .okf --strict` (conformant, 74 concepts) and `kmctl check` (all checks passed).
- r1: `test_publish_default_threshold_posts_low_findings` passes no `--min-severity`, unpacks exactly one comment, and checks that both low findings are in it. With the default back at high, no comment is posted and the unpacking fails. It asserts fails_when.
- r2: `test_action.py` asserts the default is `low` and that the post step's env passes `inputs.min_severity`. r3: the workflow test parses the real publish command with the agent's parser and asserts `min_severity == "low"`, so `--min-severity high` (or medium) fails it. r4: the test asserts the high phrase and the medium phrase, and that the old phrase is gone.
- The two below-threshold tests now pass `--min-severity high` explicitly, so they still cover the "found nothing" path.
- The three report findings: (1) ADR 0057's new Correction names `okf-vs-change`, `AUDITS`, the other three audits and `action/prompts/` as gone, points to `action/prompt.md`, and says the "Where it belongs" reasoning still holds. Both quoted headings exist in the 2026-11-26 Correction. The heading suffix "the shipped audits" separates it from the earlier 2026-11-27 Correction, and strict OKF validation passes. (2) ADR 0060's Correction states the threshold, the replace-on-nothing behaviour, the new default and why. (3) The tutorial now says two pages name candidates.py and ADR 0046 comes in through its `packages/kmctl/` folder source. That matches `source_matches` (action/agent.py:365-370). The heading changed to "cover", and "reads the three pages" at line 128 is still true.
- A wide grep for min-severity, "default high", "finding is high" and "at or above high" over md, yml, py and toml, skipping release notes, prototypes and .loop. Remaining hits: ADR 0017:116, which sits in its 2026-10-17 Correction (history, as the plan says), and kmaudit check_instructions.py:30, a generic example. Nothing else. `publish --help` prints "Default: low". The publish description, how-to line 437, the overview, action.yml and the workflow comment all agree.
- The ack swap (new ack against overview and 0057) is kmctl's own output. The summary has no severity claim.

## Findings

- f1 (design, not blocking): findings are "mismatches only", each citing the lines that contradict it (action/agent.py:87-88), so the new high test, "a claim the code contradicts", covers every finding. Run 46016947512's third finding (a wrong reason, the count still right) would read as high under it, though it is closer to low. Suggested fix: rate by what a reader would get wrong, not by whether the code contradicts the claim, since every finding does. For example: high when a reader who follows the page would use a name, default, path or step that does not exist or does something else; low when the page is wrong but a reader would still act correctly. Then update the r4 test phrase and the tutorial sentence to match. At min_severity low this hides nothing, so it does not block.

## Notes

On local main ADR 0060 is still `status: draft`, and a draft's body can usually be edited in place instead of gaining a Correction. The briefing says this work will be cherry-picked onto the PR #83 branch, where 0060 is accepted, so the Correction is right there. Check that it applies cleanly after 0060's acceptance edits.
