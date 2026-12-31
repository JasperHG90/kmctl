---
type: verdict
title: 'Verdict: kmctl-decision-bar plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of kmctl-decision-bar: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:18:16+00:00'
slug: kmctl-decision-bar
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

Round 1's three findings are resolved. One new gap remains. The new Correction rule (dated lines under a single `## Correction` heading) conflicts with the heading form that `kmctl decision supersede` writes and that `kmctl schema decision` documents, and neither file is in scope (p4). The fix is a revision: pick one form and bring the tools into scope. The approach holds.

## Checked

- Round 1's verdict and the revised plan against p1-p3.
- p1: action/prompt.md:23, docs/tutorials/audit-your-repository-with-the-agent.md:159, docs/how-to/install-the-plugin-and-the-ci-action.md:327 and docs/reference/commands.md:592 all prescribe a Correction section or a superseding draft. All are now in O2's touches and its test.
- p2: kmctl-okf-indexes O17 adds `kmctl check --base REF` and has the action pass `--base origin/$GITHUB_BASE_REF` on pull requests, so O6 adds a warning to an existing path. kmctl-decision-quality has depends_on [] and says the tickets that change how records are written depend on it, so the new edge makes no cycle. Because O6 lives inside `kmctl check`, it no longer conflicts with cut-ceremony's checks-mode test.
- p3: O7 names a `new:` path. .okf/decisions/ runs to 0065, and mcp-server claims 0064, a number that is already taken. The plan numbers its record at build time, which avoids a collision.
- The Correction form in code: kinds.py:34 and 165-170, supersede.py:121, and the kmaudit sections.py prefix match (`Correction`, which accepts either form). In .okf/decisions/ every Correction heading is dated (`## Correction, YYYY-MM-DD`). `kmctl check` does not enforce the `then` pattern, so nothing fails at once. The conflict is in what the agent is told against what the tools write.
- Problems, goals and outcomes against the prose. Each problem is fixed by an outcome, each prose change has an outcome, O7 is correctly `support`, and the needs are consistent. The one gap is that O2's touches miss the tools behind the new Correction form (p4).

## Findings

- p1: resolved.
- p2: resolved.
- p3: resolved.
- p4: the single `## Correction` heading with dated lines conflicts with supersede.py, which appends a new dated heading, and with the decision schema in kinds.py and the commands reference. Neither file is in scope, and the plan does not say what happens to the 35 records that already hold dated sections.

## Notes

kmctl-short-decisions counts words before the first `## Correction` heading. Its count works with either form.
