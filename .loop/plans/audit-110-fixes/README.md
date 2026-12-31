---
type: plan
title: 'Plan: audit-110-fixes'
description: "Plain-path sources put a page in review_due and the audit's scope, and the pages the audit of pull request 110 found stale are corrected."
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T22:28:37+00:00'
slug: audit-110-fixes
epic: null
depends_on: [renumber-lists-leftovers]
priority: null
schema_version: '2.0'
---

# audit-110-fixes

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none

## Intent

The knowledge audit on PR #110 found seven pages to look at. The worst is
a code bug: `kmctl check` accepts a docs page's `sources` as plain paths or
as `{resource}` mappings, and kmctl's `review_due` reads both (`field` in
`packages/kmctl/src/kmctl/okf.py` takes a plain string as its own
resource), but the audit's page matcher (`action/agent.py`,
`changed_pages` and `pages_touched`) reads only `{resource}` mappings, so a
page with plain-path sources (the upgrade guides in `docs/how-to/`) never
comes into an audit. After this ticket the matcher takes plain paths too, which also makes ADR
0060 and `docs/tutorials/audit-your-repository-with-the-agent.md` true
again. The other findings are stale text: a dated line under
`## Corrections` in ADR 0034 (mv writes no log line, ADR 0066), ADR 0070
(the briefing no longer lists handoffs) and ADR 0072 (the verb is `kmctl
accept N`); the summary of `check` in `docs/reference/mcp-tools.md` (it
returns an object with `fixed`, `mentions` and `findings` once
renumber-lists-leftovers, which adds `mentions`, has landed); and the suggest
bullet of `.okf/architecture/overview.md` (it also posts the unfilled and
renumber comments). The outcome: a page whose sources are plain paths
comes into the audit's scope when one of them changes, and
the audit's seven findings are answered.

## Problems

- P1: A page whose `sources` are plain paths, which kmctl check accepts, never comes into the audit's scope.
- P2: ADR 0034, 0070 and 0072, the MCP reference's summary of check and the architecture page's suggest bullet state facts the code no longer holds.

## Goals

- G1: Every page whose sources name a changed file is reviewed, whatever form its sources take.
- G2: The pages the audit found stale say what the code does.

## Outcomes

### O1: The audit's matcher reads plain-path sources
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: tests that the audit's changed_pages and pages_touched take a docs page with plain-path sources when one of them changed
- seen by: operator

### O2: The stale pages the audit found are corrected
- kind: behaviour
- goal: G2
- fixes: P2
- needs: none
- touches: `.okf/decisions/0034-kmctl-mv-renames-a-concept-and-rewrites-the-links-to-it.md`, `.okf/decisions/0070-review-due-runs-on-demand-not-in-the-briefing-or-ci.md`, `.okf/decisions/0072-a-pull-request-fails-only-on-the-drafts-it-adds-and-its-author-accepts-them-by-commit-suggestion.md`, `docs/reference/mcp-tools.md`, `.okf/architecture/overview.md`
- checked by: kmctl check passes, each ADR has a dated Corrections line for its stale fact, and the two pages name what the code does
- seen by: operator

## Could invalidate this plan

- none
