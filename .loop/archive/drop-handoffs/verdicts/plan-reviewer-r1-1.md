---
type: verdict
title: 'Verdict: drop-handoffs plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of drop-handoffs: reject.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T15:32:30+00:00'
slug: drop-handoffs
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The plan's version scope no longer holds: version PR #102 merged and v2.0.0 was published before the plan was written, so the removal cannot land in v2.0.0 (p1). The approach to the code and text is otherwise sound.

## Checked

- PR #102 (`release: v2.0.0`) is MERGED at 2026-12-02T15:15:55Z; tag v2.0.0 points at edb7585f; `gh release view v2.0.0` is published and its notes tell users to write handoffs with `new` (kind `handoff`) and list them with the `handoffs` tool. The v2.0 guide on origin/main says "Handoffs still work".
- `kmctl check` has no handoff special case (checks.py); a leftover `.okf/handoffs/` folder is a plain section that needs an index.md. `ALLOWED_FIELDS` limits what kmctl reads or writes, not what check accepts, so dropping `handoff_key` does not make leftover files fail check.
- After the change `review_due` no longer skips `handoffs/` (review_due.py:312) and the CI agent no longer skips them (action/agent.py:467), so leftover handoffs with a past `stale_after` show as due. Acceptable if the guide tells users to delete the folder.
- No hidden consumer in kmaudit, the `starter` template or copier.yml (`git grep -il handoff` finds none). The vendored okf validator runs only on this repo's `.okf/`, which has no handoffs folder.
- `bundle-weaver` and `backfill` use "handoff points" as plain English. `packages/kmctl/apm/.apm/agents/bundle-weaver.md` is in kmctl's own package, not okf's; it still stays.

## Findings

- p1 (premise, invalidates plan): the plan targets v2.0.0 before #102 merges, but v2.0.0 is already released with handoffs. The operator must re-decide the target (likely the next major, with `docs/how-to/upgrade-from-v2-0-to-vX-Y.md` per the a-breaking-release-has-a-guide rule, leaving the v2.0 guide as history). O3, G2, the outcome grep's allow-list and the branch base (feat/drop-handoffs sits on a3551c8d, before the release merge) follow from that choice.

## Notes

Files that name handoffs and sit in no `touches`: `.okf/proposals/kmctl-structure-only.md` and `tests/scripts/test_check_wheel.py`. The build will find them; they do not change the approach.
