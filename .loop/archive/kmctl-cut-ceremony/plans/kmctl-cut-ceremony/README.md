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
compare every page, concept or docs/ page, with its own last commit and
ignore `verified` entries entirely, so an edit always clears a page and the
`edited after verification` and `unverified` reasons go; drop the summary's
`concepts changed` reason, which only `kmctl summary ack` (dropped by
`kmctl-drop-summary-ack`) clears; and make `kmctl decision accept`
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
imports `_block` and `outside_verify` from `verify.py`, and `accept.py`
imports `_PERSON`; this ticket moves them to a new module,
`new:packages/kmctl/src/kmctl/verified.py`, that `summary.py`,
`review_due.py` and `accept.py` import, since `kmctl-drop-summary-ack`
builds after it. `accept.py` appends a
log line today; this ticket drops that call, as `kmctl-drop-log-writes`
drops the others.

Measured on this repository (main at 1ad9eaef, 2026-11-30, by running
`review_due` with every page's baseline set to its own last commit and no
`unverified`, `edited after verification` or `concepts changed` reason):
`kmctl review due` lists 12 entries today: 4 `unverified`, 2 `edited after
verification`, 5 `source changed` and the summary's `concepts changed`.
Under the new rule it lists 5, the same 5 decisions with a source changed
after their own last commit (0015, 0016, 0018, 0020 and 0046). The 7 pages
that hold a `verified` entry and are due today could never leave the list
once verify is gone; under this rule an edit to each clears it.

Outcome that shows it worked: in a fresh `kmctl init` repository, a branch
that adds a draft decision and runs `kmctl decision accept N --by human:ada`
gets a record with `status: stable` and one `verified` entry naming
`human:ada`; `kmctl --help` lists no `verify`; and `kmctl review due` does not
list a new concept with no `verified` entry until one of its sources changes,
and an edit to a due page clears it.

## Problems

- P1: `kmctl verify` is a stamp step a person must take on every page an agent writes, and nobody takes it
- P2: `kmctl decision accept` writes only `status: stable` and a log line, so no page says who accepted a decision
- P4: The summary's `concepts changed` reason lists `.okf/summary.md` whenever a concept changes after it, and only `kmctl summary ack`, which the epic drops, clears it
- P5: `kmctl review due` decides by `verified` entries: a page without one is due as `unverified` (4 today), and a page with one is compared with its verification commit, so once verify is gone nothing clears it (7 due today, 2 of them `edited after verification`)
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
- touches: `packages/kmctl/src/kmctl/verify.py`, `new:packages/kmctl/src/kmctl/verified.py`, `packages/kmctl/src/kmctl/summary.py`, `packages/kmctl/src/kmctl/review_due.py`, `packages/kmctl/src/kmctl/accept.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_verify.py`, `kmctl verify`
- checked by: a help test that `kmctl --help` lists no `verify` verb; `outside_verify`, `_block` and the person-id pattern `_PERSON` move to `new:packages/kmctl/src/kmctl/verified.py`, which `summary.py`, `review_due.py` and `accept.py` import, with their tests; no module imports `kmctl.verify`
- seen by: operator

### O2: `kmctl review due` compares every page with its own last commit and ignores `verified`
- kind: behaviour
- goal: G1
- fixes: P5
- needs: O1
- touches: `packages/kmctl/src/kmctl/review_due.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_review_due.py`, `kmctl review due`
- checked by: tests that a concept or docs page with no `verified` entry is not due for that and is due when a source changed after its own last commit; that a page with an old `verified` entry whose source changed after that entry is due, and an edit to the page clears it; that no page is ever listed as `edited after verification`; `--base` keeps working; the `Next:` line in `__init__.py` names no `kmctl verify`; on this repository the list holds the 5 decisions measured in the intent
- seen by: operator

### O9: `kmctl review due` drops the summary's `concepts changed` reason
- kind: behaviour
- goal: G1
- fixes: P4
- needs: O2
- touches: `packages/kmctl/src/kmctl/review_due.py`, `packages/kmctl/tests/test_review_due.py`, `kmctl review due`
- checked by: tests that `.okf/summary.md` is never listed with `concepts changed` when a concept changed after it, with and without `--base`, and is still listed for `stale_after passed` or a changed source like any page
- seen by: operator

### O3: `kmctl decision accept` writes `status: stable` and a `verified` entry through one library function
- kind: behaviour
- goal: G2
- fixes: P2
- needs: O1
- touches: `packages/kmctl/src/kmctl/accept.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_decision_accept.py`, `kmctl decision accept`
- checked by: tests that `accept(root, number, by, now)` changes only the `status` line and adds `verified: [{by: human:<id>, at: <UTC second>}]`, writes no log line, refuses a non-draft and a `by` that is not `human:<id>`, and leaves a record `kmctl check` and strict OKF validation pass; the CLI takes `--by` and defaults it to `human:` plus the `gh api user` login, refusing with the `--by` fix when `gh` gives none
- seen by: calling code

### O4: A decision record: kmctl records no per-page verification, and review due compares every page with its own last commit
- kind: support
- goal: G3
- fixes: P3
- needs: O1, O2
- touches: `.okf/decisions/*.md`, `kmctl decision supersede`
- checked by: the new record supersedes ADRs 0006, 0023, 0055 and 0059 through `kmctl decision supersede`, and says trust in a page now comes from review due (an edit since the sources changed), so the briefing's lead rule follows review due instead of the `verified` stamp; `kmctl check` and strict OKF validation pass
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
- touches: `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/tests/test_briefing.py`, `.claude/rules/okf-bundle.md`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/docs-layout.md`, `packages/kmctl/apm/claude/.apm/instructions/docs-layout.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/docs-layout.instructions.md`, `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/apm/.apm/skills/audit/SKILL.md`, `packages/kmctl/apm/.apm/skills/write-docs/SKILL.md`, `action/knowledge-ci.sh`, `action/prompt.md`, `action/agent.py`, `tests/test_agent.py`
- checked by: the Claude Code and Antigravity copies change (no OpenCode copy): the paragraph on `kmctl review due --base` and one `kmctl verify`, the "a `kmctl verify` alone" sentence, and the log-constraint items "a decision accepted" and "a concept verified" go, and the accept paragraph says accept writes `verified`; the docs-layout `docs-front-matter` constraint says review due compares a page with its own last commit, not its newest `verified` entry; `tests/test_rules.py` and `packages/kmctl/tests/test_apm_package.py` pass; a grep test that no shipped rule, skill, the briefing, the CI script, the prompt or the agent's PR comment names `kmctl verify`; the agent test that the PR comment offers no `kmctl verify` command; the briefing's seed rule `unverified-is-a-lead` (`briefing.py`) is reworded so that a page `review due` lists (its sources or the page changed since its last commit) is a lead, not a fact, and a missing `verified` entry no longer makes a page a lead, with a briefing test that the old wording is gone and the token budget test still passes; and the okf-bundle `## Trust` paragraph says `verified` is written when a person accepts a decision, not by a per-page check (review finding p4, plan round 2)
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
- touches: `docs/reference/commands.md`, `docs/tutorials/audit-your-repository-with-the-agent.md`, `docs/how-to/accept-or-drop-draft-decisions-before-review.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/explanation/who-decides-a-decision-record.md`, `docs/explanation/where-kmctl-fits-in-knowledge-management.md`, `packages/kmctl/README.md`
- checked by: `packages/kmctl/tests/test_docs.py` passes; a grep over `docs/` and `packages/kmctl/README.md` finds no `kmctl verify`; the `kmctl decision accept` reference names `--by`, its `gh` default and the `verified` entry; the `kmctl review due` reference drops `unverified`, `edited after verification` and `concepts changed`, and says each page is compared with its own last commit; `kmctl check --fix` leaves the docs indexes current
- seen by: operator

## Could invalidate this plan

- none
