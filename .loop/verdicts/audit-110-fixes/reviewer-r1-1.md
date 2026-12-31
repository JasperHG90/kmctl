---
type: verdict
title: 'Verdict: audit-110-fixes reviewer round 1'
description: 'reviewer verdict for round 1 of audit-110-fixes: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T23:02:53+00:00'
slug: audit-110-fixes
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan says. `local_sources` reads plain-path and `{resource}` sources and drops URLs. `changed_pages` and `pages_touched` both use it, and no other code in `action/agent.py` reads `sources`. The five stale facts the PR #110 audit found are fixed, and so are the two extras from the PR #112 audit. Every new claim matches the code on origin/main. Nothing blocks.

## Checked

- Diff read in full: action/agent.py, tests/test_agent.py, ADR 0026, 0034, 0070 and 0072, docs/reference/mcp-tools.md, docs/how-to/keep-decision-numbers-unique.md and .okf/architecture/overview.md.
- The worktree's HEAD is e84ef599, which does not contain #112, so the `mentions` and `left` text has no code behind it in this tree. I fetched origin/main (be831068, which has #112 and #113) and applied the patch to a copy of it in my scratchpad. It applied cleanly, and `pytest tests/test_agent.py` passed there (135 tests). In the worktree it passes too (132), and `uv run kmctl check` says all checks passed. I did not run a full stamp, as the briefing asked.
- r2: in the merged copy I put origin/main's agent.py back. Both `-k plain_path` tests then failed, so they catch the broken matcher. The pages_touched test commits its pages before `prev`, so the page's own path never puts it in the set. Only the source match can. It also checks that a page whose source did not change stays out.
- r3: ADR 0034's line is true: ADR 0066 says no kmctl verb writes to the log. ADR 0070's line is true: ADR 0080 drops handoffs, and briefing.py only reports Setup. ADR 0072's `kmctl accept N` matches the CLI. In origin/main, mcp_server.py's check returns `fixed`, `mentions` and `findings`, so the new mcp-tools summary is right.
- r4 (judgment): action/agent.py has `_flag_unfilled`, one comment per unfilled draft, and `_flag_renumbers`, one file comment per added record whose number the base took. The bullet now names both, next to the Commit suggestion and the accept file comment. Holds.
- Extras: ADR 0026's correction matches starter/justfile.jinja (`install: _merged` runs `{{apm}} install` alone) and ADR 0075, which removes `plugin patch`. test_starter.py already asserts this. The how-to's `left` lines match `_echo_left` in origin/main's `__init__.py`: they come after the `fixed` lines and leave out lines the base holds as they are. Both extras are correct.
- No checklist lines were printed.

## Findings

None.

## Notes

- `_echo_left` prints `left  FILE:LINE  TEXT`, with two spaces after `left`. The how-to and that function's own docstring show one. A reader loses nothing, but you could match them in a later edit.
- The overview bullet breaks its last sentence early ("A fork's or a bot's pull" / "request gets ..."). The rendered page is not affected.
- This change must land on top of #112. It merges cleanly with origin/main.
