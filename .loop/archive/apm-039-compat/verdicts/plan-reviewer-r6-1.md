---
type: verdict
title: 'Verdict: apm-039-compat plan-reviewer round 6'
description: 'plan-reviewer verdict for round 6 of apm-039-compat: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T10:04:47+00:00'
slug: apm-039-compat
pass: plan-reviewer
round: 6
body_schema: verdict/1
---

## Summary

Fail on one finding. p9 is resolved: spike 19 runs the one switch (`apm uninstall [-g]` with APM 0.33.0, then `apm install` with 0.39.3) in both scopes and ends with one script hook per harness, okf's four skills, no okf Stop handler and no plugin; spike 18 shows why keeping the lockfile fails. The rewrite is consistent, but the four-folder declaration silently drops okf's two agents (p10). That is a revision, not a rethink: a spike or an operator acceptance settles it.

## Checked

- p9 against spike 19 (README, stdout): both uninstalls and both installs exit 0; the 0.33.0 uninstall removes the lockfile, which is why spike 18's "no trustworthy local deployment baseline" errors do not come back.
- Spike 19's open limit (Antigravity's hook path is `./hooks/antigravity/...`, relative): settled by earlier evidence. antigravity.py's docstring cites spike:kmctl-thin-cli/2 that agy runs hooks in `.agents/`, and spike 5 resolved the path from `.agents/` to the copied script.
- R2 and R4 against spikes 16 and 17: the four folders install at project scope (both harnesses) and at `-g` under 0.39.3, and at project scope under 0.33.0. The skills reach each other through `${CLAUDE_SKILL_DIR}/../validate/...`, which still works because all four folders land side by side.
- What the whole-repo install delivers today, from an integration-test consumer under /tmp/pytest-of-vscode (okf-skills' apm.yml is `type: hybrid`): okf's skills, its MCP server, its Stop hook, and `agents/bundle-weaver.md` and `agents/event-analyzer.md` deployed to `.claude/agents/`. skills/backfill/SKILL.md lines 89-118 launch both agents. That is p10.
- The 2.0 facts: P1-P5 each map to an outcome (P3 to O3 and O4); every outcome's `needs` names what it waits on (O3 on O1 and O2, O4 on O3, O5 and O6 on O2); O1, O2, O5 and O6 are behaviours that can ship alone and O3 and O4 are support; touches cover what the prose changes, including doctor.py where O1, O2, O5 and O6 change it. The eval's 12 rows cover O1 (r1-r5), O2 (r6, r7), O3 (r7, r8), O4 and O5 (r9-r11) and O6 (r12). Decision number 0078 is free (newest is 0077).

## Findings

- p1, p2, p3, p4, p5, p6, p7, p8: still resolved.
- p9: resolved by spike 19; R6 now cites it, and r10 asks the switch page for exactly that switch.
- p10: open, blocking. okf's bundle-weaver and event-analyzer agents stop shipping and nothing in the plan says so. Settle it with a spike (can APM install okf's agents/ files without the plugin path, under 0.39.3 and 0.33.0, in both scopes?) or with an operator acceptance written into the plan, then line O2, O6 and the rows up with the answer.

## Notes

For the builder, not blocking:

- O6 at user scope must look where APM put the skills, which follows CLAUDE_CONFIG_DIR (spike 6), not only `~/.claude/skills/`; and a project-scope install should not warn when the skills sit at user scope instead, or the other way round.
- doctor's `okf-skills` check reads the lock entry for `scaccogatto/okf-skills` (doctor.py:64, 383); with four folder dependencies the lock holds four entries, and test_doctor.py's fixtures (OKF_AGENTS at line 45) assume the whole repo.
- O5 lists `kmctl update` as a touch; it is a command, not a path. Harmless if lint accepts it.
