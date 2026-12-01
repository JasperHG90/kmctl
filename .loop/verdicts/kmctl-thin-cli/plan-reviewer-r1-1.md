---
type: verdict
title: 'Verdict: kmctl-thin-cli plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-thin-cli: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:24:23+00:00'
slug: kmctl-thin-cli
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The cut is sound. The MCP tools cover every verb it removes: the six from kmctl-mcp-server, `decisions` for listing drafts, and `candidates` added here. Risk 2 is settled by spike:kmctl-thin-cli/2 and the operator's decision to drop the agy agents and the Stop wrapper. Three things stop it passing. Risk 1 (does agy start the uvx-launched server at all) is still open with no spike. The starter's install recipes still call `plugin patch`, and no outcome touches them, which also leaves `kmctl update` unrun after `apm install`. And agy's /audit loses the agent it dispatches. Each can be fixed by revising the plan; none forces a rethink.

## Checked

- CLI today (`packages/kmctl/src/kmctl/__init__.py`): the 14 top-level entries match the plan. The `new` kinds (5 concept kinds plus doc), `review due`, `decision accept|supersede|candidates`, `mv`, `handoffs` and `schema` each map to a tool: from kmctl-mcp-server's table, or to `candidates` (O1). `accept` stays as `kmctl accept`, and `verify` and `summary ack` go in sibling tickets. Coverage is complete.
- `candidates.candidates(root, since)` and `default_since` exist, so O1's tool can mirror them.
- spike:kmctl-thin-cli/2 (README, run.json): APM 0.39.2 writes no agy agents and the same root-relative okf Stop path, it parks okf-skills for Claude, and today's patch still works. That answers risk 2 and supports keeping the 0.33.0 pin. The spike itself notes that agy's hook cwd is inferred from spike:apm-hands-back/3 (agy 1.4.0), and the plan says so.
- The patch callers are in the starter justfile, starter README, starter pre-commit config, install docs, `init`'s next step, doctor's fixes, and antigravity.py and opencode.py. All but starter/justfile.jinja are in some outcome's touches (p2).
- The audit skill dispatches kmctl-auditor, and the agent ships in `packages/kmctl/apm/.apm/agents/` (p3).
- depends_on: kmctl-mcp-server, cut-ceremony, drop-summary-ack and briefing-ci-explainer, with no cycle. These cover the tools, the removal of verify and ack, and the removal of the CI review-due steps the plan hands off.
- Facts against prose: P1 to P7 and G1 to G5 match the prose. O1 to O11 cover the CLI cut, the callers, patch, OpenCode, the records and the grep test. The only gap in touches is p2.

## Findings

- p1: listed risk 1 has no spike and no acceptance. One agy session can settle it for this ticket and kmctl-mcp-server together.
- p2: the starter's `just install` and `install-frozen` still call `plugin patch`, no outcome touches them, and nothing runs `kmctl update` after `apm install`, which O8's handler removal assumes.
- p3: agy's /audit dispatches kmctl-auditor, which this ticket removes from agy. Say what /audit does in agy.

## Notes

- Proposal item 3 says `review due` "becomes an MCP tool (and stays in the CLI)", and item 7 lists it among the verbs that become MCP-only. The plan follows item 7, and the dispatch brief agrees. If item 3 is the operator's intent, `review due` stays in the CLI.
- Removing `plugin patch --undo` leaves no command that cleans up an existing `.agents/plugins/kmctl/` or OpenCode files from earlier installs. Decide while building whether `kmctl update` removes them.
