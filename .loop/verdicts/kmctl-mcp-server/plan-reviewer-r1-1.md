---
type: verdict
title: 'Verdict: kmctl-mcp-server plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-mcp-server: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:23:37+00:00'
slug: kmctl-mcp-server
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach holds. The server follows kmaudit's pattern, and every library function the tool table names exists. The tools cover every verb kmctl-thin-cli removes from the CLI, with `candidates` added by thin-cli. The facts match the prose. Two Antigravity premises rest on evidence that does not show them: whether agy hands kmctl's accept a `cancel` at all (p1), and whether agy starts the uvx-launched server (p2). Each can be settled by one short agy session, and both can share it. Neither means the plan must be rethought.

## Checked

- Every function in the tool table exists: `concepts.new_concept` (with `key`, `stale_after`, `sources`, `draft`), `docs.new_doc`, `supersede.supersede`, `mv.mv`, `checks.run_checks`, `review_due.review_due`, `handoffs.live_handoffs`, `kinds.schema`, `accept.accept`. `candidates.candidates` is left for thin-cli. Every mirrored CLI verb has `--json`, so O1's "matches `--json`" test can be written.
- Coverage against the CLI in `packages/kmctl/src/kmctl/__init__.py`. `new` registers decision, practice, proposal, prototype and handoff, plus `new doc`, and all six are in the `new` tool. The `review` group has only `due`. The `decision` group has accept, supersede and candidates. `verify` and `summary ack` go in sibling tickets. Nothing the CLI loses lacks a tool.
- kmaudit's server (`packages/kmaudit/src/kmaudit/mcp_server.py`) and its apm.yml `uvx --from git+...#subdirectory=packages/kmaudit` entry match the plan's design. kmctl's shared apm.yml already declares okf's `bundle` server in `dependencies.mcp`, so placing kmctl's server there is consistent.
- Prototype `.okf/prototypes/mcp-elicitation/`: the README and the headless and interactive logs back the Claude Code claims (the resolver, a headless cancel, a dialog when interactive). There is no agy section, and events.jsonl has one ask and no answer (p1).
- depends_on: no cycle. cut-ceremony leaves `accept(root, number, by, now)` with `gh api user` as the default `by`, which the elicitation form's identity default needs. short-decisions supplies the Decision sentence, and accept-by-suggestion supplies the PR route. These dependencies match the prose.
- Facts against prose: O1 to O8 each map to prose. The handoff skill is in O1's touches. The rules are in O2 and O8, and the briefing is in O8. O4 is support and waits on every behaviour. O3's doctor checks match the `claude.okf-mcp` and `antigravity.okf-mcp` pattern in doctor.py.
- The operator accepted risk 1 (no dialog in agy) as a warning. That acceptance stands. p1 is about whether the plan's answer to it can reach the agent.

## Findings

- p1: the agy run left one `ask` and no `answer` in the server log, so the `cancel` result O6 builds may never reach an agy agent. Needs a spike, or the routes placed where agy's agent will see them.
- p2: this ticket moves /handoff to the MCP tool, so agy needs to start the uvx git server now, and no spike shows it does. kmctl-thin-cli waits on this ticket to prove it.

## Notes

- Decision 0064 already exists (`0064-the-audit-job-reaches-bifrost-over-the-lab-tailnet.md`). `kmctl new decision` will assign the next free number at build time, so the planned file name will change.
- The session-id env var is fixed when the server starts. After `/clear` in the same Claude Code process, a handoff with no key may update the previous session's file. Check this while building.
- Proposal item 3 says `review due` "stays in the CLI", and item 7 makes it MCP-only. This plan does not remove it, so the point belongs to kmctl-thin-cli.
