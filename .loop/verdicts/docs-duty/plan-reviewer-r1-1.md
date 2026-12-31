---
type: verdict
title: 'Verdict: docs-duty plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of docs-duty: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-06T16:12:04+00:00'
slug: docs-duty
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works and the scope fits the issue, so there is no reason to split. Two facts need fixing before the build starts. O2's check depends on a SKILL.md edit listed in O3, while `needs` says O3 waits on O2. And the new top-level `summary:` key in SKILL.md front matter is a format risk that no gate in this repo would catch.

## Checked

- Read the plan, facts.json and issue #135, and the current `briefing.py`, `check_docs` in `checks.py`, the `scaffold.py` block and docs README text (line 185), the write-docs SKILL.md, and the check exit logic in `__init__.py`.
- Ran `kmctl init` then `kmctl briefing` and `kmctl check` in a scratch repo. Worst-case briefing today is 1669 chars, about 418 tokens. Rough additions (Verbs docs clause about 130 chars, a whole write-docs summary about 80 more, a setup docs item about 20) come to about 475 tokens. That fits under 500 but leaves little room, which the build will settle.
- `kmctl check` passes warnings unless `--strict` is set. action.yml does not pass `--strict`, so "warns, exit 0" holds for the action and the default CLI.
- Init writes docs/README.md from `scaffold.py`, which O1 already touches.
- The Could invalidate section says none, with no spike to read.

## Findings

- p1: O2 checks that the write-docs line is whole. That depends on the `summary:` in write-docs SKILL.md, which O3 owns. The `needs` link is reversed (O3 needs O2, when it should be O2 needs O3), so plan.split would order the work wrongly and O2 would fail its own check on its own.
- p2: A top-level `summary:` key falls outside the Agent Skills front-matter fields. The skill goes through apm to both Claude Code and Antigravity, and no test loads it in either harness. Use `metadata.summary`, or spike whether apm install and both harnesses still load the skill with that key.

## Notes

- O2's setup-line docs item and O4's check warning both rest on the same "beyond what init writes" test. Build it once (in docs_index or checks) and import it in both places, so the two cannot disagree. Also decide whether the warning fires when `docs/` is missing entirely: `check_docs` currently skips in that case.
- This repo's own CLAUDE.md/AGENTS.md carry the kmctl block with the old duty 4. Re-run init or update them so kmctl follows its own new duty. Neither file is in any outcome's touches.
- Repos that run `kmctl check --strict` will fail on the new warning. The decision record should say so.
