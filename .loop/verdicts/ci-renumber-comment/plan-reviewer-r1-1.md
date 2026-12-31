---
type: verdict
title: 'Verdict: ci-renumber-comment plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of ci-renumber-comment: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T20:51:45+00:00'
slug: ci-renumber-comment
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach for the CI comment works. Spike 1 shows decision_renumbers, on a merge checkout, names the same path that diff_ranges keys, and suggest already posts file comments on records the pull request adds. Three facts need fixing before the plan goes ahead. The "reply" route for the agent fix has no agent that acts on it (p1). O3 is labelled support but can stand alone (p2). O3's touches leave out the MCP check tool, which makes the same renumber (p3). None of these means rethinking the plan.

## Checked

- R1 and spike ci-renumber-comment/1: I read README.md, stdout.txt, stderr.txt (only uv and git-clone warnings), run.json (exit 0) and files/spike.py's output. On a merge built as GitHub builds it, decision_renumbers returned decisions/0002-pr -> decisions/0003-pr, and diff_ranges keyed only .okf/decisions/0002-pr.md. The evidence settles the path question. The claim that GitHub accepts a file comment rests on suggest's existing subject_type: file comments (action/agent.py file_comment_body and its branch in suggest), which is enough.
- decision_renumbers (checks.py:732) and fix_decision_numbers (mv.py:412) on origin/land/fix-renumbers-clash. decision_renumbers reads the working tree, which is the merge checkout in the CI suggest job (.github/workflows/ci.yml, actions/checkout with fetch-depth 0 and the default ref). Its docstring says it handles the trees before and after the merge, so the CLI fix the comment names works from a local branch that has not merged the base.
- The CLI check (__init__.py) and the MCP check tool on the branch both call fix_decision_numbers, and both drop the moves already made when mv raises ConceptError (p3).
- The MCP check tool on the branch has a base parameter, so an agent can run check with fix and base through MCP, as O2 assumes.
- suggest in action/agent.py: has_current, bot_comments, edit and delete by mark, and _flag_unfilled is a working model for keep, edit and delete. Gating: suggest skips draft pull requests, forks and bot authors, so the clash comment is skipped there too. That is acceptable, since the knowledge check still fails.
- briefing.py ROUTING and TOKEN_BUDGET: this repository's briefing is about 351 of 500 estimated tokens, so there is room for one more sentence.
- .github/workflows/hermes-interactive.yaml and .github/prompts/interactive-system.md, for the reply route (p1).
- The Problems, Goals and Outcomes sections against the prose: O1 and O2 match the intent paragraph. O3 and P3 come from the relayed note.

## Findings

- p1: the comment's "reply" route for the agent fix has no agent behind it. Hermes needs /hermes, cannot push, and does not load kmctl's briefing. The plan has to say the agent fix means asking your own coding agent in a checkout.
- p2: O3 is kind support but stands alone and nothing needs it. It should be a behaviour, which also lets plan.split move this unrelated fix to its own ticket.
- p3: O3's touches leave out mcp_server.py, whose check tool calls fix_decision_numbers and loses partial moves the same way.

## Notes

The comment is keyed by mark on the old path. Once the person renumbers, the record's path leaves the diff, and bot_comments still finds the comment by mark to delete it. The builder should give the clash comment a mark of its own, apart from SUGGEST_MARK and UNFILLED_MARK, so the accept suggestion's has_current check does not count it. The comment is refreshed only on pull_request events, so if main takes the number after the last push, the comment waits for the next push. The knowledge check has the same limit.
