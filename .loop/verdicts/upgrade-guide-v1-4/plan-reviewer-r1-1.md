---
type: verdict
title: 'Verdict: upgrade-guide-v1-4 plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of upgrade-guide-v1-4: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-07T12:47:00+00:00'
slug: upgrade-guide-v1-4
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The plan is a single docs page, and it works as written. `scripts/release_notes.py` `guide()` takes the highest final tag below the new tag (v1.3.0), sees that the minor version changes, and looks for `docs/how-to/upgrade-from-v1-3-to-v1-4.md` at the ref the notes read. That is the exact name the plan uses. No open risk could break it.

## Checked

- `scripts/release_notes.py` lines 172-206: the span is formatted as `v{major}-{minor}-to-v{major}-{minor}` with no prefix for kmctl, it checks the file exists with `git cat-file -e ref:path`, and the link points to `blob/{tag}/{path}`. Tags: v1.3.0 is the newest final release, so v1.4.0 gives `upgrade-from-v1-3-to-v1-4.md`.
- `.claude/rules/releases.md` a-breaking-release-has-a-guide: the name, the folder, and merging before the real release run all match the plan.
- The existing guide `docs/how-to/upgrade-from-v0-18-to-v1-0.md` sets the precedent.
- The 2.0 facts: one problem, one goal, one behaviour outcome with `needs: none`. The touches (the new page plus the generated how-to README) match the prose.
- Eval rows r1 and r2 cover the page, its index entry, `kmctl check`, and what the guide says.

## Findings

None.

## Notes

PR #143 is still OPEN. Row r2 judges the guide's claims (what the rewrite adds, and that CI does not fail before the user runs it) against the code, so build after #143 is on main, or check the claims against #143's branch. The guide link also works only when the next release is a minor bump to 1.4.0. A patch release would get NO_GUIDE.
