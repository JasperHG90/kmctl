---
type: plan
title: 'Plan: stable-needs-a-human-accept'
description: A decision record a change adds with a non-draft status and no human verified entry fails like a draft and gets the accept suggestion, with no dialog an agent accepts through kmctl accept once the author said yes in chat, and every agent surface says a draft may be pushed and is accepted from the pull request.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-04T14:44:51+00:00'
slug: stable-needs-a-human-accept
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# stable-needs-a-human-accept

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

Three changes to how a decision record gets accepted.

First, a decision record a change adds (relative to `--base`) whose status
is not draft, and that has no `verified` entry whose `by` starts with
`human:`, counts as an unaccepted draft. `kmctl check --no-drafts --base`
fails it, with a message naming `kmctl accept N` or the CI suggestion as the
fix. The action's draft check fails it too: `action/knowledge-ci.sh` runs
that same `kmctl check --no-drafts --base`, which reaches `check_drafts` in
`packages/kmctl/src/kmctl/checks.py` through `run_checks`, so one change
covers both. The suggest job in `action/agent.py` posts the accept Commit
suggestion for it. Records already on the base are never judged, the same
rule `check_decision_lengths` uses. Without `--base`, the new condition
uses `added_files` as `check_decision_lengths` does (untracked or added
since HEAD), while drafts keep failing everywhere as today. That keeps the
10 of 83 records in this repository that have no human entry from failing.

Measured over this repository's history: of the 17 decision records added
since `kmctl accept` started writing a `verified` entry (ADR 0068's commit
2017ec43, records 0067 to 0083), 9 (0067, 0068, 0069, 0070, 0072, 0073,
0074, 0075, 0076) were first committed as `status: stable` with no human
`verified` entry. They still have none on main. Each would have failed the
new check on its pull request. The other repository's PR #160 adds 3 more
(ADRs 0050 to 0052, hand-edited from draft to stable). There the draft check
passed and the suggest job posted nothing.

Today `accepted_text` in `packages/kmctl/src/kmctl/accept.py` refuses any
status but draft, and `suggest` skips any record that is not a draft. So
`kmctl accept N`, the MCP `accept` tool and the suggestion all learn to
accept an unaccepted non-draft. They add the human `verified` entry; a
draft becomes stable as today, and any other status stays as it is, so a
record the same change supersedes keeps `deprecated`.

Second, when kmctl's MCP `accept` tool cannot show a dialog (the client
declared no elicitation capability, as in Claude Code in VS Code, or the
dialog was cancelled, as Antigravity does at once), its refusal and cancel
messages tell the agent to run `kmctl accept N` itself, whose `--by`
defaults to the gh login, but only once the author has said accept in chat.
Today `_ask` and the cancel branch in `packages/kmctl/src/kmctl/mcp_server.py`
send the agent to `no_dialog_routes()`, and the okf-bundle rule says "Never
run `kmctl accept` for them". The rule's four copies, the MCP INSTRUCTIONS
and docstrings, the `kmctl accept --help` epilog and the user docs change to
match. This reverses part of ADR 0074, so the ticket writes a new draft
decision record that partly supersedes it, written with kmctl's `new` and
`supersede` (with `part`) tools and following the template in
`packages/kmctl/src/kmctl/kinds.py` `DECISION_GUIDE`. Its Risks name what
the change gives up: a CLI accept proves less than a dialog that the person
said yes. The part-one check is the backstop against hand edits, not
against an agent that runs the CLI unasked.

Third, every surface that guides an agent says plainly that pushing a
draft is fine. PR #160's agent told its author that CI fails while a record
is a draft, then hand-edited the status to stable. In fact CI fails only
once the pull request is marked ready for review with a draft it adds still
in it (`fail-when-ready`, ADR 0072), and the suggest job posts the accept
Commit suggestion on the pull request. So the agent **MAY** push a draft and
open the pull request; the author accepts with the suggestion or
`kmctl accept N`; nobody sets `status` by hand. The surfaces: the
okf-bundle rule's drafts constraint (its four copies), the SessionStart
briefing in `packages/kmctl/src/kmctl/briefing.py` (kept within its
500-token `TOKEN_BUDGET`; it is about 387 tokens in this repository today),
the MCP INSTRUCTIONS and the `check` and `decisions` tool descriptions, the
`kmctl check --no-drafts` help and the draft check's failure message, and
the duty text in `packages/kmctl/src/kmctl/scaffold.py` and `AGENTS.md`
where a clause fits.

Most unaccepted stable records were not hand-edited: kmctl wrote them.
The `new` tool's `draft` parameter defaults to false
(`packages/kmctl/src/kmctl/mcp_server.py`), so a decision an agent writes
without it is stable; 0067, 0070, 0074 and 0076 were stable in the commit
that added them. `kmctl init` writes ADR 0001 stable too, so with the new
check alone every new repository's first pull request would fail. So a
decision the `new` tool writes is a draft by default (an explicit
`draft: false` still writes stable, for a person who accepts it at once),
and `kmctl init` writes ADR 0001 as a draft, which its author accepts like
any other: on the pull request, or with `kmctl accept 1`.

The outcome that shows it worked: on a fixture branch that adds a record as
`status: stable` with no human `verified` entry, `kmctl check --no-drafts
--base` fails naming `kmctl accept N`, the suggest job's test posts a Commit
suggestion that adds the `verified` entry, and committing it makes the check
pass. And the MCP `accept` tool, called by a client without elicitation,
returns a refusal that names `kmctl accept N` and the author's yes in chat.
And the rule, the briefing and the draft check's message each say a draft
may be pushed and is accepted from the pull request, and none says the
status may be set by hand.

## Problems

- P1: A decision record a change adds with its status hand-set to stable and no human `verified` entry passes `kmctl check --no-drafts --base` and the action's draft check, and the suggest job posts no accept suggestion for it
- P2: A client that cannot show a dialog (no elicitation, or a cancelled dialog) leaves the agent no accept path it may drive, so the agent hand-edits the status instead
- P4: kmctl itself writes unaccepted stable records: the `new` tool writes a decision stable unless the agent passes `draft`, and `kmctl init` writes ADR 0001 stable
- P3: The surfaces that guide an agent never say a draft may be pushed and is accepted from the pull request, so agents claim CI fails on any draft and hand-set the status to stable

## Goals

- G1: Every decision record a pull request adds reaches review accepted by a named person, whatever its status line says
- G2: An author whose client shows no dialog can have the agent accept a decision once they say accept in chat
- G3: An agent pushes a draft and leaves its acceptance to the author on the pull request, and never edits `status` by hand

## Outcomes

### O1: kmctl accept, the MCP accept dialog and accepted_text accept an unaccepted non-draft record
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/accept.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_decision_accept.py`, `packages/kmctl/tests/test_mcp_server.py`
- checked by: tests that accept a stable record with no human verified entry (adds the entry, status stays stable), keep a deprecated record deprecated, still refuse a record that already has a human entry, and still write today's bytes for a draft
- seen by: operator

### O2: kmctl check --no-drafts and the action's draft check fail an added non-draft record with no human verified entry
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/tests/test_check.py`, `action.yml`, `action/knowledge-ci.sh`, `tests/test_ci.py`, `docs/reference/commands.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/how-to/accept-or-drop-draft-decisions-before-review.md`
- checked by: test_check cases for an added stable record with no human entry (fails, message names kmctl accept N and the CI suggestion), one with a human entry (passes), one on the base (never judged), and the no-base case
- seen by: operator

### O3: The suggest job posts the accept Commit suggestion for an added non-draft record with no human verified entry
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: a test_agent suggest case on a pull request adding a stable record with no human entry, asserting the posted suggestion's lines equal `accepted_text` and that its body does not call the record a draft
- seen by: operator

### O4: With no dialog, the MCP accept tool, the okf-bundle rule and the docs send the agent to kmctl accept N once the author said accept in chat
- kind: behaviour
- goal: G2
- fixes: P2
- needs: none
- touches: `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/src/kmctl/decisions.py`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `.claude/hooks/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_mcp_server.py`, `docs/how-to/accept-or-drop-draft-decisions-before-review.md`, `docs/reference/mcp-tools.md`, `docs/explanation/who-decides-a-decision-record.md`, `docs/explanation/what-you-do-and-when.md`, `docs/start-here.md`, `docs/how-to/install-kmctl-with-apm.md`, `packages/kmctl/README.md`
- checked by: test_mcp_server cases for the no-elicitation refusal and the cancel message (both name kmctl accept N and the author's yes in chat), the okf-bundle body hash re-pinned in OLD_RULES with the four copies equal, and kmctl check
- seen by: operator

### O5: A new draft decision record partly supersedes ADR 0074 for the no-dialog CLI fallback
- kind: support
- goal: G2
- fixes: P2
- needs: O4
- touches: `.okf/decisions/0074-agents-drive-kmctl-through-its-mcp-server-and-accept-a-decision-only-through-a-dialog.md`, `.okf/decisions/index.md`, `.okf/summary.md`
- checked by: kmctl check (template sections, word caps, related paths) and okf's validate with --strict; the record holds Context with Who this affects, Decision with RFC 2119 key words, the three Consequences subsections naming the weaker proof of a CLI accept under Risks we accept, and Revisit when
- seen by: operator

### O6: The rule, briefing, MCP instructions and check help and message say a draft may be pushed, is accepted from the pull request, and its status is never set by hand
- kind: behaviour
- goal: G3
- fixes: P3
- needs: O2, O4
- touches: `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `.claude/hooks/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/scaffold.py`, `AGENTS.md`, `packages/kmctl/tests/test_briefing.py`, `packages/kmctl/tests/test_check.py`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_mcp_server.py`, `packages/kmctl/tests/test_init.py`
- checked by: tests that the four rule copies, the briefing (still under TOKEN_BUDGET in the worst-case tests) and the draft check's message say a draft may be pushed and is accepted from the pull request, and that none says the status may be set by hand
- seen by: operator

### O7: kmctl's new tool writes a decision as a draft by default, and kmctl init writes ADR 0001 as a draft
- kind: behaviour
- goal: G1
- fixes: P4
- needs: none
- touches: `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/src/kmctl/concepts.py`, `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/tests/test_new_concept.py`, `packages/kmctl/tests/test_mcp_server.py`, `packages/kmctl/tests/test_init.py`, `docs/reference/mcp-tools.md`, `docs/tutorials/get-started-with-kmctl.md`
- checked by: tests that the new tool with no draft argument writes a decision with status draft and with draft false writes stable, and that kmctl init's ADR 0001 has status draft and passes kmctl check without --no-drafts
- seen by: operator

### O8: The design pages and reference describe accepting an unaccepted record and the draft default
- kind: support
- goal: G1
- fixes: P4
- needs: O1, O7
- touches: `.okf/architecture/overview.md`, `.okf/manifesto.md`, `docs/reference/decision-records.md`, `docs/how-to/accept-or-drop-draft-decisions-before-review.md`
- checked by: kmctl check and the knowledge audit on the pull request
- seen by: operator

## Could invalidate this plan

- none
