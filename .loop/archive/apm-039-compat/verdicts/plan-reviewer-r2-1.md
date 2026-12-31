---
type: verdict
title: 'Verdict: apm-039-compat plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of apm-039-compat: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T08:40:58+00:00'
slug: apm-039-compat
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

Fail. The revision fixes all four round-1 findings. Spikes 6 and 7 answer R5 and R4, and their stdout backs up their READMEs. Two new mismatches between the facts and the code remain. O2 depends on O1 but says `needs: none`, because the integration tests O2 moves to 0.39.3 assert the briefing hook that 0.39.3 refuses in its current form (p5). O1's touches leave out every test file its hook change breaks (p6). Both are fixes to the facts. The approach holds.

## Checked

- Round 1's verdict (plan-reviewer-r1-1) and each finding against the revised plan and facts.json.
- Spike 7: README outcome and stdout. It ran the full 0.33.0 to 0.39.3 bisect, and its exit codes and okf counts match R4 and O3's floor. It also shows okf's own `bundle` server parked as a transitive server under 0.39.0 and later. That does no harm, because kmctl's package declares its own `bundle`, which spike 4 found in `.mcp.json`.
- Spike 6: README outcome and stdout. The settings command is an absolute path under CLAUDE_CONFIG_DIR, the script ran with exit 0, and the real ~/.claude was untouched.
- The integration tests that run a real install (test_apm_package.py:735, test_doctor.py:1046 and :1074, test_antigravity.py:290), to see what they assert about the hook.
- Which tests and scripts read HOOK_COMMAND, HOOK_MARK, the hooks.json files and release.py's HOOKS/HOOK_HINTS.

## Findings

- p1, p2, p3, p4: resolved, as described in the front matter.
- p5: O2 needs O1. Moving the pin to 0.39.3 without the script hook fails O2's own integration tests and drops the briefing hook for users.
- p6: O1's touches name no tests, though changing the hook command breaks several existing ones and its checked_by adds new ones.

## Notes

Round 1's note still applies: under 0.39.3, okf's Stop hook path in `.agents/hooks.json` changes, so drop_apm_okf_stop and doctor's antigravity.apm-hooks check need a decision in O2. O2 already touches antigravity.py and doctor.py for this. The old-form assertion `not antigravity.apm_okf_stop_present(consumer)` in the integration tests will keep passing whatever is decided.
