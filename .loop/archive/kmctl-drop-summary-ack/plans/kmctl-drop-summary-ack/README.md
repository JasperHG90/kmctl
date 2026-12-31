---
type: plan
title: 'Plan: kmctl-drop-summary-ack'
description: Remove kmctl summary ack, the .okf/.acks/ files, the summary freshness check and the action's summary input, so the summary is best-effort, with the rules, record and docs that describe them.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:12:16+00:00'
slug: kmctl-drop-summary-ack
epic: kmctl-structure-only
depends_on:
- kmctl-cut-ceremony
priority: null
schema_version: '2.0'
---

# kmctl-drop-summary-ack

Relayed from: none

## Intent

Item 1 of .okf/proposals/kmctl-structure-only.md (not yet committed), decided
by the maintainer: the summary stays, best-effort. The agent updates
`.okf/summary.md` when a change makes it wrong, and nothing checks that it
did. `kmctl summary ack`, the ack files under `.okf/.acks/`, the freshness
check (the `kmctl check` warning and `--summary-current`) and the CI
action's `summary:` input go. The briefing's `summary current` and
`summary behind: N` state goes with them, since it reads the same freshness
rule. The 500-word limit warning stays. This repository's `.okf/.acks/`
folder is deleted.

Each line that describes the ack or the freshness check changes here too:
the okf-bundle rule (Claude Code and Antigravity copies), the `CLAUDE.md`
block `kmctl init` writes, the summary kind's and the `checked` field's
schema text, the CI prompt, the manifesto, the overview diagram, the summary
and the `docs/` pages. A decision record says why. Split from
`kmctl-cut-ceremony` on 2026-11-30.

It depends on `kmctl-cut-ceremony` for code: `summary.py` imports `_block`
and `outside_verify`, which that ticket moves out of `verify.py`, and
`kmctl review due`'s summary reason, which reads the ack, goes in that
ticket. Shared files, with no dependency for that: the okf-bundle rule
copies, `action/knowledge-ci.sh`, `action/prompt.md`,
`packages/kmctl/src/kmctl/briefing.py` (`kmctl-briefing-ci-explainer`
removes the due count from the same state line),
`docs/reference/commands.md` and the manifesto.

Measured on this repository (main, first-parent, since 2026-10-01): 16 of
194 non-loop commits wrote an ack under `.okf/.acks/`. In PR #90
(.okf/prototypes/accept-by-suggestion/README.md, not yet committed), the
only CI failure after an accept was the summary freshness check: every
accept changes a concept, so with the check on, every accept needs a summary
edit or an ack before CI passes.

Outcome that shows it worked: in a fresh `kmctl init` repository, a branch
that adds a concept and accepts a draft decision passes `kmctl check` and the
CI action's checks mode with no summary edit and no ack; `kmctl summary ack`
and `--summary-current` are gone from help, and the action has no `summary:`
input.

## Problems

- P1: The summary freshness check fails a pull request after any concept change, including every accept, unless someone edits the summary or runs `kmctl summary ack` (16 ack commits here since 2026-10-01)
- P2: Rules, the `CLAUDE.md` block, schema text, the CI prompt, ADRs, the manifesto, the overview diagram, the summary and docs pages describe the ack and the freshness check, so they would contradict the code once it is cut

## Goals

- G1: The summary is best-effort: no ack step, and no check fails or warns because it is behind
- G2: Rules, CI text, ADRs and docs say the summary is best-effort and name no ack

## Outcomes

### O1: The summary ack and freshness check are gone
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/summary.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/tests/test_summary.py`, `packages/kmctl/tests/test_check.py`, `packages/kmctl/tests/test_briefing.py`, `action.yml`, `action/knowledge-ci.sh`, `packages/kmctl/tests/test_action.py`, `kmctl summary ack`, `kmctl check --summary-current`
- checked by: tests that `kmctl check` reports no summary-behind finding after a concept change and still warns on the 500-word limit; `kmctl summary ack` and `--summary-current` are gone from help; the briefing's state line and `--json` carry no summary state; the action test shows no `summary:` input and no ack message in the job summary; this repository's `.okf/.acks/` folder is deleted
- seen by: operator

### O2: A decision record: the summary is best-effort, with no ack and no freshness check
- kind: support
- goal: G2
- fixes: P2
- needs: O1
- touches: `.okf/decisions/*.md`, `kmctl decision supersede`
- checked by: the new record supersedes ADRs 0027, 0048, 0054, 0056 and 0058 through `kmctl decision supersede`, restating what of 0027 stays (the summary itself and its 500-word limit); `kmctl check` and strict OKF validation pass
- seen by: operator

### O3: Rules, the CLAUDE.md block, schema text and the CI prompt stop naming the ack
- kind: support
- goal: G2
- fixes: P2
- needs: O1
- touches: `.claude/rules/okf-bundle.md`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/src/kmctl/kinds.py`, `action/prompt.md`, `packages/kmctl/tests/test_init.py`
- checked by: the Claude Code and Antigravity copies change (no OpenCode copy) to say the agent updates the summary when a change makes it wrong, with no ack and no "puts the summary behind" lines; the `CLAUDE.md` block's summary step names no `kmctl summary ack`; the summary kind's and `checked` field's schema text name no ack file; `tests/test_rules.py` and `packages/kmctl/tests/test_apm_package.py` pass; a grep test that no shipped rule, skill, the `CLAUDE.md` block, the briefing or the CI prompt names `summary ack` or `.okf/.acks`
- seen by: operator

### O4: The manifesto, overview diagram and summary drop the ack
- kind: support
- goal: G2
- fixes: P2
- needs: O2
- touches: `.okf/manifesto.md`, `.okf/architecture/overview.md`, `.okf/summary.md`
- checked by: the manifesto's verb list and I4 (the `checked` summary field) say what kmctl now does; the overview diagram and its verb table drop the ack write, `summary.py`'s freshness role and the `kmctl summary ack` row, and every id in its Depicts section resolves (checked by hand per `.claude/rules/diagrams-stay-current.md`); the summary drops "an agent's `kmctl summary ack` is no review" and "the briefing and `kmctl review due` say so"; `kmctl check` passes
- seen by: operator

### O5: Docs pages stop describing the ack, the freshness check and the `summary:` input
- kind: support
- goal: G2
- fixes: P2
- needs: O1
- touches: `docs/reference/commands.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/explanation/why-one-hook-and-report-only-audits.md`
- checked by: `packages/kmctl/tests/test_docs.py` passes; a grep over `docs/` and `packages/kmctl/README.md` finds no `summary ack`, `--summary-current`, `.okf/.acks` or `summary:` input; `kmctl check --fix` leaves the docs indexes current
- seen by: operator

## Could invalidate this plan

- none
