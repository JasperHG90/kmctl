---
type: verdict
title: 'Verdict: drop-handoffs plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of drop-handoffs: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T16:06:40+00:00'
slug: drop-handoffs
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

No open risk could break the plan. p1 is resolved: the target is v2.1.0, the operator accepted the semver break on the record (Intent), and the guide follows the a-breaking-release-has-a-guide rule.

## Checked

- `scripts/release_notes.py` `_guide` (lines 173-205): it takes the newest final tag below the new one (v2.0.0, or a v2.0.x patch if one ships first), sees a different (major, minor) pair, and looks for `docs/how-to/upgrade-from-v2-0-to-v2-1.md` at the notes' ref. A MINOR bump to 2.1.0 links the guide, provided it is merged before the release run, as the rule says. The Release workflow takes MINOR as an explicit input, so nothing forces a major bump.
- Branch base: HEAD is bada9ca6 (merge of #103), above edb7585f (v2.0.0). Only tag `v2.0.0` exists in v2.*.
- The 61-file count matches `git grep -il handoff` over the plan's paths. Files outside every `touches` are the expected ones: `pin.py`, `bundle-weaver` (both copies), `backfill`, the agent-report fixture, the v1.0-to-v2.0 guide (kept as history), deployed APM copies under `.claude/skills/write-docs` and `.claude/hooks/...` (refreshed, as the Intent says), plus the two round-1 notes below.
- No check or test ties the repo's `CLAUDE.md`/`AGENTS.md` block to `scaffold.BLOCK`, so if the work is split, O2 (scaffold) and O4 (CLAUDE.md) can land in separate PRs without a gate failing in between.
- Facts against prose: P1-P4 map one-to-one to O1-O4. O1 is the only behaviour and stands alone. O2-O4 are text that follows O1, so `needs: O1` is right.

## Findings

- p1 (premise): resolved. The plan targets v2.1.0 with a v2.0-to-v2.1 guide, and the branch is rebased on current main.

## Notes

Build-time catches, not findings:

- `tests/scripts/test_check_wheel.py:23` lists `kmctl/_skills/handoff/SKILL.md` in a made-up wheel member list. That is a fixture name, so it does not depend on the feature. Rename it or add it to the grep allow-list.
- `.okf/proposals/kmctl-structure-only.md:28` names `handoffs` as a planned MCP tool in a proposal that was never built. It is history like the old guides. Either list it in the outcome grep's allow-list or add a Correction.
- `supersede` on accepted ADRs 0008 and 0009 from a draft record: confirm the tool allows a draft superseder. If it does not, the record waits for acceptance. That changes the order of steps, not the approach.
