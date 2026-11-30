---
type: plan
title: 'Plan: kmctl-briefing-ci-explainer'
description: Take kmctl review due out of the session briefing and the CI action's checks, record why, and add a docs/ explainer that tells a user what to do at each step from session start to merge.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:12:18+00:00'
slug: kmctl-briefing-ci-explainer
epic: kmctl-structure-only
depends_on:
- kmctl-cut-ceremony
- kmctl-drop-summary-ack
priority: null
schema_version: '2.0'
---

# kmctl-briefing-ci-explainer

Relayed from: none

## Intent

Item 3 of .okf/proposals/kmctl-structure-only.md (not yet committed), decided
by the maintainer: `kmctl review due` keeps existing, on demand, but it is no
longer shown in the briefing or run in CI. The briefing's state line drops
`N concepts due for review (kmctl review due)` and keeps the live handoffs.
The CI action's checks mode (`action/knowledge-ci.sh`) drops both review due
sections (the branch's `--base` list and the full list) and runs
`kmctl check` alone; `action.yml`'s description and the starter workflow's
comment say so. A decision record supersedes ADR 0029, keeping its one-hook
rule (invariant I1).

A new explainer, `new:docs/explanation/what-you-do-and-when.md`, tells a user
what they do at each step of the flow that exists once the ceremony is cut:
session start (nothing to do), the agent writing pages and draft decisions,
the person accepting each draft once with `kmctl decision accept`, pull
request CI checking structure and drafts left on a ready pull request, merge,
and, any time later, asking your agent what is due for review. That last
step names no CLI verb: `kmctl-thin-cli` makes review due an MCP tool only
(`review_due`, served by `kmctl-mcp-server`), so the page says to ask the
agent. `kmctl-mcp-server` lands after this ticket and edits this page; it
names the `review_due` tool there, so this page never names a tool that
does not exist yet. The explainer describes the flow
`kmctl-cut-ceremony` (no verify, accept writes `verified`) and
`kmctl-drop-summary-ack` (no ack, no freshness check) leave, so this ticket
depends on both: before them the page would describe steps that still exist
or commands that do not. `kmctl-accept-by-suggestion` and `kmctl-mcp-server`
add their accept routes to this page later.

The `docs/` pages, the package README, the manifesto and the overview
diagram drop their lines on the briefing's due count and CI's review due
list. The CI agent's comment and prompt mention neither: their `kmctl verify`
and `summary ack` lines change in `kmctl-cut-ceremony` and
`kmctl-drop-summary-ack`. Split from `kmctl-cut-ceremony` on 2026-11-30.

Shared files, with no dependency for that:
`packages/kmctl/src/kmctl/briefing.py` (`kmctl-drop-summary-ack` drops the
summary state from the same line, `kmctl-mcp-server` rewords the `Verbs:`
line), `action/knowledge-ci.sh` (`kmctl-okf-indexes` and
`kmctl-accept-by-suggestion` add `--base` to its `kmctl check`), and
`kmctl-thin-cli`'s O6, which plans the same CI change: whichever ticket lands
first makes it.

Measured on this repository (2026-11-30): the briefing is 1,803 characters
(about 451 of its 500-token budget, I3) and its state line is 87 of them;
the due count goes, so about 16 tokens free up. The CI action listed
`kmctl review due` in the job summary of each of the 42 pull requests merged
into main since 2026-10-01, and by design (ADR 0005) never failed one for a
due page, so no one was asked to act on it.

Outcome that shows it worked: `kmctl briefing` in a repository with a due
concept prints a state line with no due count; the action's checks mode on
the same repository writes only the `kmctl check` report to the job summary
and passes; and the explainer page names only verbs `kmctl --help` lists.

The briefing's help (`kmctl briefing`, in `packages/kmctl/src/kmctl/__init__.py`),
the SessionStart hook's description (`HOOK_DESCRIPTION` in
`packages/kmctl/src/kmctl/plugin.py`) and the shipped Claude Code hook file
(`packages/kmctl/apm/claude/.apm/hooks/hooks.json`) also say the briefing
shows "what is due"; they change with the briefing. The Antigravity hook file
(`packages/kmctl/apm/antigravity/.apm/hooks/hooks.json`) carries no such
text.

## Problems

- P1: The briefing shows a due count and the CI action lists review due on every pull request (42 since 2026-10-01), though nobody is asked to act on either
- P2: ADR 0029, the docs pages, the package README, the manifesto and the overview diagram say the briefing and CI show what is due, so they would contradict the code once it changes
- P3: No single page tells a user what they do, and when, from session start to merge

## Goals

- G1: Review due is on demand only: neither the briefing nor CI shows it
- G2: ADRs and docs say where review due shows, and one page tells a user what to do when

## Outcomes

### O1: The briefing stops showing a due count
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/src/kmctl/plugin.py`, `packages/kmctl/apm/claude/.apm/hooks/hooks.json`, `packages/kmctl/tests/test_briefing.py`, `packages/kmctl/tests/test_plugin.py`, `kmctl briefing`
- checked by: briefing tests that the state line and `--json` carry no due count and that `briefing.py` no longer calls `review_due`, and the I3 test that it stays under the 500-token budget; `briefing.py`'s docstring, the `kmctl briefing` help, `HOOK_DESCRIPTION` and the description in the Claude Code `hooks.json` say nothing about what is due, and `HOOK_DESCRIPTION` still equals the `hooks.json` description
- seen by: operator

### O2: The CI action's checks mode runs only `kmctl check`
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/knowledge-ci.sh`, `action.yml`, `starter/.github/workflows/ci.yml.jinja`, `packages/kmctl/tests/test_action.py`
- checked by: action tests that `knowledge-ci.sh` on a repository with a due concept passes and writes no review due section to the job summary, on a pull request and on a push; `action.yml`'s description and the starter's comment name no `kmctl review due`
- seen by: operator

### O3: A decision record: the briefing and CI show no review due
- kind: support
- goal: G2
- fixes: P2
- needs: O1, O2
- touches: `.okf/decisions/*.md`, `kmctl decision supersede`
- checked by: the new record supersedes ADR 0029, keeping its one-hook rule (I1), and says CI runs `kmctl check` alone while audits stay report-only (ADR 0005); `kmctl check` and strict OKF validation pass
- seen by: operator

### O4: The manifesto, overview diagram, docs pages and README stop saying the briefing and CI show what is due
- kind: support
- goal: G2
- fixes: P2
- needs: O1, O2, O3
- touches: `.okf/manifesto.md`, `.okf/architecture/overview.md`, `docs/reference/commands.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/how-to/start-a-repository-with-kmctl-starter.md`, `docs/explanation/why-one-hook-and-report-only-audits.md`, `packages/kmctl/README.md`
- checked by: the manifesto's first point names no "what is due for review"; the overview's CI edge, checks-mode paragraph and briefing row drop review due, and every id in its Depicts section resolves (checked by hand per `.claude/rules/diagrams-stay-current.md`); `packages/kmctl/tests/test_docs.py` passes; a grep over `docs/` and `packages/kmctl/README.md` finds no sentence saying the briefing or the CI action shows what is due; `kmctl check` passes
- seen by: operator

### O5: An explainer page says what a user does, and when
- kind: support
- goal: G2
- fixes: P3
- needs: O4
- touches: `new:docs/explanation/what-you-do-and-when.md`, `docs/explanation/README.md`
- checked by: the page walks session start (nothing to do), the agent writing pages and draft decisions, the person accepting each draft once with `kmctl decision accept`, pull request CI checking structure and drafts left on a ready pull request, merge, and, any time later, asking the agent what is due for review, with no CLI verb named for that step; a docs test that every `kmctl` verb it names exists in `kmctl --help`, which treats an MCP tool name (such as `review_due`, once `kmctl-mcp-server` adds it) separately and never looks it up in `kmctl --help`; `kmctl check --fix` lists it in the folder index
- seen by: operator

## Could invalidate this plan

- none
