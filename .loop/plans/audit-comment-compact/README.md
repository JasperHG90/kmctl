---
type: plan
title: 'Plan: audit-comment-compact'
description: The pull request reread's comment becomes short and readable - counts first, one bullet per finding, the pages that hold on one line, the evidence folded away - and lists only findings at or above min_severity.
slug: audit-comment-compact
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T15:56:22+00:00'
---

# audit-comment-compact

Relayed from: none

## Intent

The operator finds the reread's pull request comment far too long and badly
formatted. Measured on run 46024647635 (pull request #83): `report.md`, which
publish posts, is 14,264 bytes. The agent's summary is 2,521 characters; each
finding's summary and fix run 265 to 466 characters; the checked list holds 9
pages with 63 inline `path:line` citations. The layout makes it worse: two
stacked `##` headings ("Knowledge audit", then "Agent report"), a six-column
table of prose that GitHub squeezes into tall wrapped rows, notes the agent
wrote inside a page's backticked path ("`...md (added: ...)`"), and the counts
line below four paragraphs.

The comment becomes:

- a counts line first ("**3 of 9 pages need a look** · 3 medium · 3 low"),
  then the first sentence of the agent's summary;
- one bullet per finding, most severe first: a severity mark, its title, the
  claim as a short reference (`ADR 0060:18`, or the file name for other
  pages), and the first sentence of what is wrong;
- one line naming the pages that still hold by short name, with the
  `kmctl verify` command for them;
- a collapsed `<details>` block with each finding's full text, its fix, the
  claim and contradicting lines, and each checked page's evidence.

Nothing is capped, so no run fails on length: hard caps would have sent most
of the live reports back (spike:audit-comment-compact/1 and /2). The renderer
shows first sentences, so the comment stays short however much the model
writes, and the prompt asks for a one-sentence summary per finding and a
summary of one or two sentences, without the list of holding pages and the
verify command, which the renderer writes. A checked entry's `subject` is the
page's path alone, so the renderer can name it. The comment lists only
findings at or above `min_severity` and says how many it left out, so raising
the threshold cuts what an author reads. `report.md` in the artifact keeps
the same layout, since it is what publish posts.

The last run's five real findings get fixed: ADR 0060's Context says
`kmctl review due --base` lists only verified pages (it also lists pages the
branch edited, and compares a docs page's sources without one); ADR 0057's
2026-11-26 Correction says no decision is verified (all are now); ADR 0060
says the prompt is pinned by the action's commit (this repository's workflow
runs the pull request's own script); and ADR 0060 lists the page kinds more
narrowly than the code takes them. ADR 0060's Correction about the threshold
becomes true once the comment filters.

It worked when each of the 5 live reports renders to a comment whose part
above the `<details>` block is under 3,000 bytes with every finding still in
it (524 to 2,594 bytes in spike:audit-comment-compact/4, against 3,678 to
14,264 for `report.md` today), and the five claims are corrected.

## Problems

- P1: The reread's comment is too long to read: 14,264 bytes on the last run, with the findings in a wide prose table and 63 citations inline.
- P2: The comment prints every finding whatever `min_severity` is, so raising the threshold cuts nothing an author reads.
- P3: ADR 0057 and ADR 0060 make five claims the code contradicts, as the last run found.

## Goals

- G1: An author reads the reread's comment in under a minute and knows which pages to fix and how.

## Outcomes

### O1: The comment is compact
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `action/prompt.md`, `tests/test_agent.py`, `new:tests/fixtures/agent-report-46024647635.json`
- checked by: a test that renders the last run's report (kept as a fixture) and checks the part above `<details>` is under 3,000 bytes, starts with the counts line, has one bullet per finding with its short claim, one holds line with a `kmctl verify` command, no `##` heading, and every citation and fix inside `<details>`; a test that the prompt asks for one-sentence finding summaries and no holds list in the summary
- seen by: operator

### O2: The comment lists only findings at or above min_severity
- kind: behaviour
- goal: G1
- fixes: P2
- needs: O1
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: a test that publish with `--min-severity medium` and a report of one medium and one low finding posts a comment with the medium one, without the low one, and saying one finding below medium was left out
- seen by: operator

### O3: ADR 0057 and ADR 0060 are corrected
- kind: support
- goal: G1
- fixes: P3
- needs: none
- touches: `.okf/decisions/0057-the-audit-runs-on-a-pull-request-and-comments-on-the-decisions-it-may-have-outdated.md`, `.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md`
- checked by: eval rows that grep the last Correction of each record for what it corrects
- seen by: operator

## Could invalidate this plan

- 1. Length: hard caps on the report's text would fail runs, and a renderer that only trims could still post a long comment. spike:audit-comment-compact/1 and /2 showed caps would send most live reports back, so the plan has none; spike:audit-comment-compact/4 showed the first-sentence layout keeps the visible part of every live report under 3,000 bytes.
