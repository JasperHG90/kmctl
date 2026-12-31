---
type: verdict
title: 'Verdict: stable-needs-a-human-accept plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of stable-needs-a-human-accept: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-04T14:51:41+00:00'
slug: stable-needs-a-human-accept
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works on the code as it stands, so the verdict is fail, not reject. Three facts need fixing. The plan blames hand edits, but kmctl's own `new` tool writes decisions as stable by default (p1). O1 is labelled support, but people can see it and it could ship alone (p2). The touches leave out pages that describe the behaviour the plan changes (p3).

## Checked

- `check_drafts` and `check_decision_lengths` in checks.py. The on-base set, the `--base` plumbing and `added_files` without a base are all there. `knowledge-ci.sh` reaches `run_checks`, so one change covers the CLI and the action.
- `suggest` in agent.py (lines 2112-2138). The suggestion comes from `accepted_text` and `changed_lines`. For an added stable record, the diff shows every line, so a suggestion that only adds the `verified` lines falls inside a hunk.
- `accepted_text` in accept.py, `_ask` and the cancel branch in mcp_server.py, and `gh_person`, the default for `--by`.
- The `part` mode of supersede.py keeps ADR 0074's status and writes the dated line, so O5 and r6 hold. ADR 0075 does not forbid agents running CLI verbs.
- The git history of 0067-0083: the status each had in the commit that added it, and its generated.by.
- `new`'s `draft` default in mcp_server.py and concepts.py, and the duty text in scaffold.py and AGENTS.md.
- The eval rows' test files exist: test_action.py, tests/test_agent.py and test_ci.py.

## Findings

- p1 (premise, eval r5): kmctl's `new` tool writes a decision as stable by default. That made most of the 9 measured records, and nothing in the plan changes it, so G3 is not reached.
- p2 (premise, eval r1): O1 changes what `kmctl accept N` does for a person, and it could ship alone, so it is a behaviour, not support.
- p3 (premise): the touches miss `.okf/architecture/overview.md`, `docs/reference/decision-records.md` and the manifesto line about accept.

## Notes

The approach works on the code as it stands. `check_drafts` (checks.py:1279) already has the on-base set and the `--base` plumbing that the new condition needs, and `check_decision_lengths` shows how `added_files` works without a base. `knowledge-ci.sh` reaches `run_checks` through `kmctl check --no-drafts --base`, so a single change in checks.py covers both the CLI and the action, as the plan says. `suggest` (agent.py:2112-2138) builds its suggestion from `accepted_text` and `changed_lines`. For an added stable record, the diff shows every line, so a suggestion that only adds the `verified` lines still falls inside a hunk. The plan must keep the rule that an on-base record is never judged in suggest too: today's draft-on-base branch should not carry over to non-drafts. That is a build detail, and O3 says "added". The supersede tool's `part` mode leaves ADR 0074's status alone and writes the dated line (supersede.py:113-176), so O5 and r6 hold. ADR 0075 does not forbid agents running CLI verbs, so 0074 is the only record that needs a partial supersede.

The plan lists no risks. None of the three findings breaks the approach, so the verdict is fail rather than reject. p1 matters most: the plan's account of the cause leaves out kmctl's own default, so the guidance outcome alone will not stop new stable records.

This one is not a finding, because the operator chose it: the check only catches a hand edit that changes the status line. An agent can hand-write a `verified: - by: human:x` entry just as easily, and the check cannot tell that from a real accept. The new ADR's Risks we accept should say so next to the weaker proof a CLI accept gives.

One ticket fits the scope. The three parts share the accept and check surfaces, and the outcomes already split them.
