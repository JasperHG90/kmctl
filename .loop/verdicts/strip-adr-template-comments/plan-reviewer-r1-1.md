---
type: verdict
title: 'Verdict: strip-adr-template-comments plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of strip-adr-template-comments: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-07T11:08:23+00:00'
slug: strip-adr-template-comments
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The plan holds up. Every accept path builds its bytes through `accepted_text`, so stripping there reaches the CLI, the MCP tool and the CI suggestion. The new check can reuse the "added" rule that `decision-length` and `decision-unfilled` already use. The spike settles R1. I found no risk the plan leaves out that could break it.

## Checked

- `packages/kmctl/src/kmctl/accept.py`: `accepted_text` keeps every body byte today. `accept()` calls it, and `action/agent.py:2260` (`suggest`) calls it too. Nothing else builds accepted bytes. `_without_code` and `_COMMENT` already exist there, so the "outside code" rule has code to reuse.
- `packages/kmctl/src/kmctl/checks.py`: `decision-length` and `decision-unfilled` call `added_files(root, since)`, which means added since the fork with `--base`, or since HEAD without it. So `uv run kmctl check` in r5 passes on 0074, which is tracked. Outside git every record counts, the same as `decision-unfilled` today, so this is no new risk.
- No code depends on HTML comments staying in a decision record. The only matches are the template builder in `concepts.py:248-253`, comment-blind counting in `decisions.py` and `checks.py`, and the action's own PR comment marks. Stripping them breaks no reader. The `rewrite` warning only covers records that were stable at the fork, so accepting a draft does not trigger it.
- spike:strip-adr-template-comments/1: stdout shows that for a whole-added record (case a) one suggestion covers lines 9-67, and applying it equals the stripped text with 0 comments left. For an on-base draft, case b posts nothing (as today) and case b2 moves from a clean suggestion to the existing `split_fallback_body`. The plan accepts that change in R1 and covers it in O2's test. This evidence answers R1.
- 2.0 facts: P1/P2 are separate causes in separate code. O1 and O3 are behaviours that can each ship alone with `needs: none`. O2 and O4 are support and wait on what they name. The touches match the prose. The eval rows r1-r6 map onto O1-O4.

## Findings

None.

## Notes

After this change, more drafts already on main get the file-comment fallback instead of a one-click suggestion (spike case b2). That is a conscious tradeoff in the plan, not a defect.
