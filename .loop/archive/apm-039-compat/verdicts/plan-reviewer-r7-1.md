---
type: verdict
title: 'Verdict: apm-039-compat plan-reviewer round 7'
description: 'plan-reviewer verdict for round 7 of apm-039-compat: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T10:14:11+00:00'
slug: apm-039-compat
pass: plan-reviewer
round: 7
body_schema: verdict/1
---

## Summary

Pass. p10 is resolved and nothing left open could break the plan.

## Checked

- Spike 20 (README, stdout, exit 0): at the pinned commit a8b96420 (the same as `plugin.OKF_COMMIT`, plugin.py:43), APM 0.39.3 refuses `agents/bundle-weaver.md` as a single file ("must end with .prompt.md, .instructions.md, .agent.md") and refuses `agents/` as a package ("no apm.yml, SKILL.md, hooks, or plugin structure"). So no pinned dependency can bring the agents, which supports the operator's choice of copies.
- The copies will deploy. `packages/kmctl/apm/.apm/agents/kmctl-auditor.md` sits in the same folder and already reaches `.claude/agents/` under 0.39.3 at project scope and `~/.claude/agents/` at `-g` (spikes 5, 16, 19 stdout). APM writes no agents for Antigravity (apm.yml comment), so r7 rightly checks `.claude/agents/` only. That is no worse than today's whole-repo install, which deploys the agents only for Claude Code.
- The switch does not collide. The 0.33.0 uninstall removes the lockfile and the old okf-skills package's `.claude/agents/bundle-weaver.md` along with it (spike 19), so the new copies do not run into spike 18's ownership refusal.
- 2.0 facts: O2's title, touches (the two new agent files, plugin.py) and checked-by now match R7 and r6/r7. Round 6's notes are folded in: O5 no longer lists `kmctl update` as a touch, and O6 touches plugin.py. P1-P5 still map to outcomes and the `needs` are unchanged and correct.

## Findings

- p1, p2, p3, p4, p5, p6, p7, p8, p9: still resolved.
- p10: resolved by spike 20 and the operator's choice of pinned agent copies, now written into O2, R7 and eval rows r6, r7 and r12.

## Notes

For the builder, not blocking:

- r12 has the briefing and doctor report missing okf agents for Claude Code too, but O6's title and checked-by mention only the skills. Build to r12. Count an absent agent at user scope as missing only where APM put it (`CLAUDE_CONFIG_DIR`, spike 6).
- r6's byte-equal check needs okf's files at `OKF_COMMIT`. Fetching them in a unit test adds a network dependency; keep the fetch in an integration-marked test, or pin sha256 hashes taken once from the commit and have the integration test confirm them. Either way, a later `OKF_COMMIT` bump has to refresh the copies, and the test is what makes that happen.
- Name the copies' source (okf commit, upstream issue ekar-is/okf-skills#77) in a comment in apm.yml or in the package README, not inside the agent files: they must stay byte-equal.
- Round 6's notes about doctor's `okf-skills` lock lookup (four lock entries now, doctor.py:64, 383) and the `OKF_AGENTS` fixture in test_doctor.py still apply.
