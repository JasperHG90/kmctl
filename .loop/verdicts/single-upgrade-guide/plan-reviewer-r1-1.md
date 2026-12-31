---
type: verdict
title: 'Verdict: single-upgrade-guide plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of single-upgrade-guide: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-03T10:26:42+00:00'
slug: single-upgrade-guide
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works: fold three guides into one, repoint the links, delete the notes for the withdrawn 2.x releases. Three facts in the plan say something the repository does not back up. O1 asks the guide to name starter CI jobs that v1.0.0 does not ship (p1). O2's test depends on O3, but O2's `needs` leaves O3 out (p2). The released v1.0.0 doctor sends readers to a guide the plan deletes from main (p3). Each needs a plan revision, not a rethink.

## Checked

- (a) `git grep` for both deleted names. Every live hit outside `.loop/` is in a touches list except `docs/how-to/README.md`, which `kmctl check --fix` regenerates (fine). The hits in `.okf/decisions/0005` and `0079` can only get a Corrections line, and the O2 grep already leaves decision records out.
- (b) Tests that read the guides: `tests/test_skills.py` and `tests/test_handoffs_gone.py` (both in touches) and `packages/kmctl/tests/test_doctor.py:1060,1253` (path only, in touches). `packages/kmctl/tests/test_help.py` skips `docs/how-to/upgrade-from-*.md` with a regex and checks no guide content. `test_docs.py`'s v0.12 test reads `install-kmctl-with-apm.md`. No other test checks content from the two guides.
- (c) v2.2.0's changes since 2.1: renumbering with `check --fix --base`, suggest-mode comments for renumbering and minimizing them, the audit taking plain-path `sources`, and Vault login for kmctl's own audit CI job (#99; v1.0.0's starter audit template still uses `AUDIT_API_KEY`). None needs a user step. The v1.0.0 notes already list them under New. `git diff v1.0.0 HEAD -- packages/kmctl/src action.yml` is empty, so main's `--help` verbs match v1.0.0. The one gap is the starter jobs in p1, which landed after v1.0.0.
- (d) `scripts/release.py` reads only `NOTES_DIR/TAG.md` for the tag it is releasing (`check_notes_range`). `scripts/release_notes.py` reads the template and git history, and its Upgrade section looks for `upgrade-from-vA-B-to-vX-Y.md` at the ref for the new span only. `tests/scripts/test_release.py`'s real-v2.1.0 test reads commit `a85df003` from history, not the working tree. `tests/test_rules.py` names the folder, which stays. Deleting `v2.*.md` is safe.

## Findings

- p1: the suggest and install jobs came after v1.0.0 (PR #124), so the guide cannot promise them on v1.0.0.
- p2: O2's grep fails until O3 deletes and edits the release notes, so O2 needs O3 or a narrower grep.
- p3: v1.0.0's doctor fix line and help text name the deleted guide, and the plan does not say how those readers reach the one guide.

## Notes

The plan lists no risks under "Could invalidate this plan", so there was no spike evidence to check.
