---
type: verdict
title: 'Verdict: correct-stale-adrs plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of correct-stale-adrs: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-07T15:36:03+00:00'
slug: correct-stale-adrs
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The plan holds. None of the eight records needs a superseding record. ADR 0085 supersedes only the /hermes and triage parts of 0035, and the release-notes part still stands, so a dated correction fits. Removing 0035's dead `sources` entries is a front-matter edit: neither the rule nor `check_rewrites` treats that as a rewrite.

## Checked

- ADR 0085's `## Supersedes` names only "the `/hermes` answers and issue triage of ADR 0035, and its `OLLAMA_API_KEY` secret". `.github/prompts/release-notes-system.md` and `scripts/hermes_release_notes.py` still exist. 0035 is `status: stable` and already has two 2026-12-04 corrections that point to 0085, so adding another fits the pattern it already uses.
- `checks.py` `check_rewrites` (line 1001): its docstring and code compare only `split_front_matter` bodies ("front matter ... not compared"). The okf-bundle rule says marks that "edit front matter ... are not a rewrite".
- I ran `review_due(Path('.'))` on main. It gives exactly three notices, all for 0035 and all `source not resolved`: hermes-interactive.yaml, hermes-issue-triage.yaml and scripts/hermes_triage.py. These are the three the plan drops, so row r1's notice assertion works (`Notice.id` contains '0035').
- I spot-checked "no decision changed" for 0070. `briefing.py` names review_due only as a verb plus a "due-is-a-lead" rule, with no count. `kmctl check` imports only `added_files` from review_due, so CI does not run review due. The decision stands and only the facts moved. Row r2 judges the other facts at build time.
- `kmctl check` and `kmctl check --base origin/main` pass on main today.

## Findings

None.

## Notes

The other pages review_due listed and the review found still hold will stay due until someone commits an edit to them. The ask covers only the records that state false facts, so this is not a risk to the plan. The comments in ci.yml and release.yml about "review due reads git history" look stale, but they are outside this plan's scope.
