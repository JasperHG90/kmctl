---
type: verdict
title: 'Verdict: apm-039-compat plan-reviewer round 5'
description: 'plan-reviewer verdict for round 5 of apm-039-compat: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T09:30:12+00:00'
slug: apm-039-compat
pass: plan-reviewer
round: 5
body_schema: verdict/1
---

## Summary

Fail on one finding. p8 is resolved: O4's checked-by and eval r4 now have doctor fail, with a fix naming the switch page, on the old inline hook or APM 0.33.0's root-relative okf Stop handler, and keep reporting a non-object hooks file; O1 says doctor recognises the old form. Round 4's notes are folded in (okf-bundle.md, summary.md and helpers.py in O4's touches; r7 says kmctl init; r11 greps summary.md). One premise is left untested (p9): the switch is measured only for the Antigravity hooks file, and O4 now makes doctor enforce a clean state on the Claude side too. A short spike settles it. The approach holds.

## Checked

- p8 against O1, O4 and eval r4: the old inline hook and the 0.33.0 okf Stop handler fail with a fix naming docs/how-to/switch-to-apm-0-39.md; the non-object hooks file case that antigravity.apm-hooks covered stays covered (doctor.py:493-510 is what it replaces).
- doctor's claude.hook check (doctor.py:393-411): it passes only on exactly one kmctl hook equal to hook_entry(), and its mismatch fix today is _update_fix, which names kmctl update. O4 touches doctor.py, so that fix moves with it.
- Spike evidence for the switch: the plan's intent cites a scratch-repo measurement of the hooks file under .agents/ with and without apm.lock.yaml. Spikes 4 to 6 are fresh installs only; spike 6 shows APM 0.39.3 keeps an apm-hooks.json ownership file next to Claude's settings.json, but no run upgrades a 0.33.0 Claude install. That gap is p9.
- Spikes 3 to 7 still settle R1 to R5 as in earlier rounds; nothing in this revision changes what they cover.
- The 2.0 facts: O4's touches and checked-by now match its prose; O1's added doctor wording is in its touches (doctor.py, test_doctor.py). No mismatch found.

## Findings

- p1, p2, p3, p4, p5, p6, p7: still resolved.
- p8: resolved. Doctor now fails on an install that skipped the switch, with a fix naming the switch page (O4, r4).
- p9: open, blocking. The switch is not shown to remove the old inline Claude Code hook from settings.json, and doctor now fails on it. If it stays, the switch page and doctor's fix need a step to remove it by hand. This is a spike question, not a rethink.

## Notes

For the builder, not blocking:

- claude.hook's mismatch fix is _update_fix (names kmctl update); once update is gone it should name the switch page for the old inline form, and the install fix otherwise. r11's grep over packages/kmctl/src will catch a leftover.
- O4's checked-by asks for a draft decision record but its touches still list no new:.okf/decisions/ entry; the builder writes it with kmctl's new tool.
