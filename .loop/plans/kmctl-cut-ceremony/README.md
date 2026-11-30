---
type: plan
title: 'Plan: kmctl-cut-ceremony'
description: Remove kmctl verify, make review due follow the docs/ rule for every concept, and make decision accept write status stable plus a verified entry naming the person, with the rules, records and docs that describe them.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T11:50:17+00:00'
slug: kmctl-cut-ceremony
epic: kmctl-structure-only
depends_on: []
priority: 1
schema_version: '2.0'
---

# kmctl-cut-ceremony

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

Items 3 and 4 of .okf/proposals/kmctl-structure-only.md (not yet committed),
decided by the maintainer: remove `kmctl verify`; make `kmctl review due`
use the docs/ convention for every concept; and make `kmctl decision accept`
the one named acceptance, writing `status: stable` plus a `verified` entry
`{by: human:<id>, at}` through one library function
(`packages/kmctl/src/kmctl/accept.py`) that the later CI suggestion and MCP
tool call. The CLI's `--by` defaults to `human:` plus the `gh api user` login.
These stay in one ticket so that, at every merged state, accepting a decision
names the person: verify goes in the same change that makes accept write
`verified`.

Each line that describes verify, the `unverified` reason or accept's log line
changes here too, so none contradicts the code: the okf-bundle rule (Claude
Code and Antigravity copies), the skills, the schema text, the CI script's,
prompt's and agent comment's `kmctl verify` lines, the manifesto, the
overview diagram, the summary and the `docs/` pages. Two decision records
say why. This split out of a larger plan on 2026-11-30; its siblings
`kmctl-drop-summary-ack`, `kmctl-drop-log-writes`,
`kmctl-briefing-ci-explainer` and `kmctl-okf-indexes` carry the rest.

Shared files, with no dependency between the tickets: the okf-bundle rule
copies, `action/knowledge-ci.sh`, `action/prompt.md`, `action/agent.py`,
`docs/reference/commands.md` and the manifesto are also edited by the
siblings, each for its own lines. `packages/kmctl/src/kmctl/summary.py`
imports `_block` and `outside_verify` from `verify.py`; this ticket moves
them to a module that `summary.py`, `review_due.py` and `accept.py` can all
import, since `kmctl-drop-summary-ack` builds after it. `accept.py` appends a
log line today; this ticket drops that call, as `kmctl-drop-log-writes`
drops the others.

Measured on this repository at plan time (main, 2026-11-30):
`kmctl review due` listed 25 pages, 8 of them for `unverified`; under the new
rule 4 of those 8 stay due (a source changed since the page's last commit)
and 4 leave, and the summary's `concepts changed` entry leaves too.

Outcome that shows it worked: in a fresh `kmctl init` repository, a branch
that adds a draft decision and runs `kmctl decision accept N --by human:ada`
gets a record with `status: stable` and one `verified` entry naming
`human:ada`; `kmctl --help` lists no `verify`; and `kmctl review due` does not
list a new concept with no `verified` entry until one of its sources changes.

## Problems

- P1: `kmctl verify` and the `unverified` reason make every page an agent writes due until a person stamps it, and nobody does (8 of 25 due pages here are due only for that)
- P2: `kmctl decision accept` writes only `status: stable` and a log line, so no page says who accepted a decision
- P3: Rules, skills, schema text, the CI text, ADRs, the manifesto, the overview diagram, the summary and docs pages describe verify, the `unverified` reason and accept's log line, so they would contradict the code once it changes

## Goals

- G1: Writing knowledge has no verify step, and review due lists a page only when something it describes changed or its date passed
- G2: Every accepted decision names the person who accepted it, written by one library function every acceptance surface calls
- G3: Rules, CI text, ADRs and docs say what verify's removal, review due and accept now do

## Outcomes

### O1: `kmctl verify` is gone
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/verify.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_verify.py`, `kmctl verify`
- checked by: a help test that `kmctl --help` lists no `verify` verb; `outside_verify`, `_block` and the person-id pattern move to their remaining callers (`review_due.py`, `accept.py`, `summary.py`) with their tests
- seen by: operator

### O2: `kmctl review due` applies the docs/ convention to every concept
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `packages/kmctl/src/kmctl/review_due.py`, `packages/kmctl/tests/test_review_due.py`, `kmctl review due`
- checked by: tests that a concept with no `verified` entry is not due for that, is due when a source changed after its own last commit, and is compared with its newest `verified` commit when it has one; the summary gets no `concepts changed` reason; `--base` keeps working; the `Next:` line names no `kmctl verify`
- seen by: operator

### O3: `kmctl decision accept` writes `status: stable` and a `verified` entry through one library function
- kind: behaviour
- goal: G2
- fixes: P2
- needs: O1
- touches: `packages/kmctl/src/kmctl/accept.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_decision_accept.py`, `kmctl decision accept`
- checked by: tests that `accept(root, number, by, now)` changes only the `status` line and adds `verified: [{by: human:<id>, at: <UTC second>}]`, writes no log line, refuses a non-draft and a `by` that is not `human:<id>`, and leaves a record `kmctl check` and strict OKF validation pass; the CLI takes `--by` and defaults it to `human:` plus the `gh api user` login, refusing with the `--by` fix when `gh` gives none
- seen by: calling code

### O4: A decision record: kmctl records no per-page verification, and review due follows the docs/ convention
- kind: support
- goal: G3
- fixes: P3
- needs: O1, O2
- touches: `.okf/decisions/*.md`, `kmctl decision supersede`
- checked by: the new record supersedes ADRs 0006, 0023, 0055 and 0059 through `kmctl decision supersede`; `kmctl check` and strict OKF validation pass
- seen by: operator

### O5: A decision record: accepting a draft writes `verified` naming the person, and no log line
- kind: support
- goal: G3
- fixes: P3
- needs: O3
- touches: `.okf/decisions/*.md`, `kmctl decision supersede`
- checked by: the new record supersedes ADRs 0050 and 0052, restating what of 0050 stays (`kmctl check --no-drafts`, the `drafts` input) until `kmctl-accept-by-suggestion` changes it; `kmctl check` and strict OKF validation pass
- seen by: operator

### O6: Rules, skills, schema text and CI text stop naming verify and accept's log line
- kind: support
- goal: G3
- fixes: P3
- needs: O1, O2, O3
- touches: `.claude/rules/okf-bundle.md`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/apm/.apm/skills/audit/SKILL.md`, `packages/kmctl/apm/.apm/skills/write-docs/SKILL.md`, `action/knowledge-ci.sh`, `action/prompt.md`, `action/agent.py`, `tests/test_agent.py`
- checked by: the Claude Code and Antigravity copies change (no OpenCode copy): the paragraph on `kmctl review due --base` and one `kmctl verify`, the "a `kmctl verify` alone" sentence, and the log-constraint items "a decision accepted" and "a concept verified" go, and the accept paragraph says accept writes `verified`; `tests/test_rules.py` and `packages/kmctl/tests/test_apm_package.py` pass; a grep test that no shipped rule, skill, the briefing, the CI script, the prompt or the agent's PR comment names `kmctl verify`; the agent test that the PR comment offers no `kmctl verify` command
- seen by: operator

### O7: The manifesto, overview diagram and summary drop verify
- kind: support
- goal: G3
- fixes: P3
- needs: O4, O5
- touches: `.okf/manifesto.md`, `.okf/architecture/overview.md`, `.okf/summary.md`
- checked by: the manifesto's verb list drops `kmctl verify` (ADR 0023); the overview diagram and its verb table drop `verify.py` and its edges, and every id in its Depicts section resolves (checked by hand per `.claude/rules/diagrams-stay-current.md`); the summary's "verifies or accepts" line names accept writing `verified`; `kmctl check` passes
- seen by: operator

### O8: Docs pages stop describing verify, the `unverified` reason and accept's log line
- kind: support
- goal: G3
- fixes: P3
- needs: O1, O2, O3
- touches: `docs/reference/commands.md`, `docs/how-to/accept-or-drop-draft-decisions-before-review.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/explanation/who-decides-a-decision-record.md`, `docs/explanation/where-kmctl-fits-in-knowledge-management.md`, `packages/kmctl/README.md`
- checked by: `packages/kmctl/tests/test_docs.py` passes; a grep over `docs/` and `packages/kmctl/README.md` finds no `kmctl verify`; the `kmctl decision accept` reference names `--by`, its `gh` default and the `verified` entry; the `kmctl review due` reference drops `unverified`; `kmctl check --fix` leaves the docs indexes current
- seen by: operator

## Could invalidate this plan

- none
