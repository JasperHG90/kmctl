---
type: plan
title: 'Plan: docs-duty'
description: Every surface an agent meets tells it to write a Diataxis docs page when a change alters what a user sees, and check warns when a bundle has none (issue 135).
tags:
- plan
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-06T16:09:01+00:00'
slug: docs-duty
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# docs-duty

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before the ticket_register tool runs.
A hand-written plan's front matter needs type: plan, title, description and
slug; the ticket_register tool fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

Issue #135. kmctl states the `docs/` versus `.okf/` split but never gives an
agent the duty to fill `docs/`. A downstream repo built 96 `.okf/` concepts
while `docs/` held no Diataxis page, and `kmctl check` stayed green. Docs are
more optional than `.okf/` (not every change is user-facing), but when a change
alters something a user sees (a command, option, API, config key, action input,
error message or other visible behaviour) the agent should be prompted to write
or update its Diataxis page, with everything in place to start. A Fable review
of the issue shaped this plan: it keeps parts A, B and D, drops C's separate
code-scoped rule, and widens E.

What changes:

- Agent-file block (`packages/kmctl/src/kmctl/scaffold.py`): duty 4 becomes an
  imperative with that trigger, the `new` tool (kind `doc`), the write-docs
  skill for picking the type, and "internal changes need no page".
- `kmctl init`: the `docs/README.md` it writes names the trigger and the tool,
  and its `Next:` line names a first docs page (`packages/kmctl/src/kmctl/__init__.py`).
- Briefing (`packages/kmctl/src/kmctl/briefing.py`): the Verbs line names `new`
  kind `doc` with the four types and the trigger (restoring what ADR 0027
  assumed; commit 7199134a dropped it); a skill may give a hand-written
  summary under `metadata.summary` in its SKILL.md front matter (the Agent
  Skills format keeps extra keys under `metadata`), which the briefing shows
  instead of the 12-word clip, and write-docs gets one; the setup line
  says, softly, that no docs page exists yet once the bundle has grown past
  what init writes. It stays within the 500-token budget.
- write-docs skill (`packages/kmctl/apm/.apm/skills/write-docs/SKILL.md`): its
  description leads with the proactive trigger, and its evals gain a proactive
  case.
- docs-layout rule (`packages/kmctl/apm/claude/.apm/instructions/docs-layout.instructions.md`,
  Antigravity copy regenerated): the "lands in the same change" constraint names
  both failures, a page with no feature and a feature with no page.
- `kmctl check` (`packages/kmctl/src/kmctl/checks.py`): warns, exit 0, when
  `.okf/` holds concepts beyond what init writes and no Diataxis folder holds a
  page, whether or not `docs/` exists. A fresh init does not warn. The setup
  line and the warning share one function for "the bundle has grown past what
  init writes and docs/ has no Diataxis page", which lives in
  `packages/kmctl/src/kmctl/docs_index.py` (O4 writes it, O2 uses it), so they
  cannot disagree. `--strict` turns it into a failure, as
  for every warning; the decision record says so.
- kmctl's MCP server instructions (`packages/kmctl/src/kmctl/mcp_server.py`)
  name the same trigger for `new` kind `doc`.
- Knowledge: two draft decision records (a user-facing change carries its docs
  page, carried by block, briefing and skill rather than a path-scoped rule;
  check warns, never fails, on a bundle with no user docs); a dated Corrections
  line on `.okf/decisions/0027-the-bundle-opens-with-a-summary-that-kmctl-keeps-in-step.md`;
  the docs reference pages for check and the briefing; this repo's own agent
  files (`CLAUDE.md`, `AGENTS.md`) refreshed with `kmctl init` so kmctl follows
  its new duty.

The outcome: in a scratch repo, `kmctl init` then the briefing name `new` kind
`doc`, its trigger and the four types, and `kmctl check` on the issue's shape
(many concepts, no Diataxis page) prints the warning and exits 0.

## Problems

- P1: The agent-file block and init give docs a permission, not a duty, and init's Next line never mentions docs.
- P2: The briefing names no docs verb or Diataxis types, cuts the write-docs line mid-sentence, and its setup line never mentions docs.
- P3: The write-docs skill and the docs-layout rule only fire on a request or a docs path, never on a user-facing change.
- P4: kmctl check passes a bundle with many concepts and no docs page.

## Goals

- G1: An agent making a user-facing change is told, wherever it looks, to write its Diataxis page with the new tool, and internal changes stay free of that duty.
- G2: A repository whose docs side was never started is visible to the people and agents running check.

## Outcomes

### O1: Block duty 4, init's docs README and its Next line assign the docs duty with its trigger and tool
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_init.py`
- checked by: test_init.py asserting the rendered block and docs/README.md name the trigger and kind doc, and init's Next line names a docs page
- seen by: operator

### O2: The briefing names new kind doc with the four types and trigger, shows skill summaries whole, and notes a missing docs side
- kind: behaviour
- goal: G1
- fixes: P2
- needs: O4
- touches: `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/apm/.apm/skills/write-docs/SKILL.md`, `packages/kmctl/tests/test_briefing.py`
- checked by: test_briefing.py asserting the Verbs line, the write-docs line not ending in an ellipsis, the setup-line docs item, and the worst-case token budget
- seen by: operator

### O3: The write-docs skill, the docs-layout rule and the MCP server instructions fire on a user-facing change
- kind: behaviour
- goal: G1
- fixes: P3
- needs: none
- touches: `packages/kmctl/apm/.apm/skills/write-docs/SKILL.md`, `packages/kmctl/apm/.apm/skills/write-docs/evals/evals.json`, `packages/kmctl/apm/claude/.apm/instructions/docs-layout.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/docs-layout.instructions.md`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_mcp_server.py`
- checked by: test_apm_package.py on the skill description and rule wording, test_mcp_server.py on the instructions
- seen by: operator

### O4: kmctl check warns, exit 0, on a bundle past init with no Diataxis page
- kind: behaviour
- goal: G2
- fixes: P4
- needs: none
- touches: `packages/kmctl/src/kmctl/docs_index.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/tests/test_check.py`
- checked by: test_check.py on the issue's shape with and without loose pages and with no docs/ folder (warns, exit 0), a fresh init (silent) and one Diataxis page (silent)
- seen by: operator

### O5: Decision records, the ADR 0027 correction, the docs reference pages and the summary record the change
- kind: support
- goal: G1
- fixes: P1
- needs: O1, O2, O3, O4
- touches: `.okf/decisions/0027-the-bundle-opens-with-a-summary-that-kmctl-keeps-in-step.md`, `.okf/summary.md`, `docs/reference`, `CLAUDE.md`, `AGENTS.md`
- checked by: kmctl check passing with the two new drafts
- seen by: operator

## Could invalidate this plan

- none
