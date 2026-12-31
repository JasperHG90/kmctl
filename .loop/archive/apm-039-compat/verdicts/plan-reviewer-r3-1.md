---
type: verdict
title: 'Verdict: apm-039-compat plan-reviewer round 3'
description: 'plan-reviewer verdict for round 3 of apm-039-compat: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T08:43:34+00:00'
slug: apm-039-compat
pass: plan-reviewer
round: 3
body_schema: verdict/1
---

## Summary

Fail on one scope gap. The round-2 revision fixes p5 and p6. The Intent now says what happens to drop_apm_okf_stop: it keeps dropping only the root-relative handler that 0.33.0 wrote, which is what `APM_OKF_STOP` in antigravity.py matches today. O3 now lists ADR 0015. One gap is left, and it breaks G1. The starter template pins APM 0.33.0 by default, so starter repos would silently get no okf skills after the release (p7). The fix is to add three files to O2's and O3's touches. The approach holds.

## Checked

- Round 2's verdict (plan-reviewer-r2-1) against the revised plan and facts.json. facts.json matches the prose for O1's touches, O2's needs and O3's touches.
- A grep over packages/, tests/ and scripts/ for HOOK_COMMAND, HOOK_MARK, hooks.json, HOOK_HINTS and `kmctl brief`. Besides O1's list it finds only test_briefing.py, test_pin.py and smoke_wheel.py. Those match the `kmctl briefing` output string, not the hook form.
- Every place that pins `apm-cli`. The repo's own workflows already run 0.39.3 (release.yml:328, test_workflows.py:157). helpers.py, test_apm_package.py, test_plugin.py, test_doctor.py and plugin.py are in O1's or O2's touches. copier.yml, starter/justfile.jinja and test_starter.py are in no outcome's touches (p7). kmaudit's own test pin (packages/kmaudit/tests/test_apm_package.py) installs kmaudit's package, which this ticket does not change, so it can stay.
- antigravity.py's APM_OKF_STOP and drop_apm_okf_stop, against the Intent's decision.

## Findings

- p1, p2, p3, p4: still resolved.
- p5: resolved. O2 needs O1.
- p6: resolved. O1's touches list the hook-form tests.
- p7: open. The starter template's default APM 0.33.0 would install the new package with no okf skills and no error. copier.yml, test_starter.py and the starter how-to belong in O2's and O3's touches.

## Notes

- For the builder: test_plugin.py:27 pins `apm-cli==0.33.0`. It is in O1's touches but moves with the pin in O2.
- ADR 0018 says kmctl runs okf's Stop check for Antigravity because APM's handler failed. Under 0.39.3 okf's own handler works, so the check may run twice at each turn end. That costs time but breaks nothing. O3 can give ADR 0018 a Corrections line if the builder decides it matters.
- copier.yml's `kmctl_ref` default is moved by the release, not by this ticket. Moving `apm_version` in the same change as the pin keeps the two defaults consistent.
