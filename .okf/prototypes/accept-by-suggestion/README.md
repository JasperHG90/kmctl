---
type: prototype
title: "Accept by suggestion"
description: "Whether accepting a draft decision by committing a GitHub suggested change gives a commit by the person, starts CI and leaves a valid record."
tags: [prototype]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T11:38:27Z
---

# Accept by suggestion

## Question

Can a person accept a draft decision by clicking **Commit suggestion** on a
review comment that CI posts? The redesign picks this over a `/accept`
comment that makes a bot push to the branch. Three things must hold: the
commit is the person's, it starts CI, and it leaves a valid record.

## Method

Draft PR #90 (closed unmerged) added a draft decision, `0066`, made with
`kmctl new decision --draft`. `post_suggestion.py` stands in for the CI
comment. For each decision file in the PR whose front matter says
`status: draft`, it posts a review comment suggesting `status: stable` plus
a `verified` entry naming the PR author. The person clicked **Commit
suggestion**. `pr90-commits.json` and `pr90-runs.json` hold what GitHub
recorded.

## Results

- The commit (`324318c3`) is authored by the person (JasperHG90) and
  committed by GitHub. A bot's push would have had the bot as author.
- It started CI: a `pull_request` run of the CI and knowledge-audit
  workflows on the new head. A push made with `GITHUB_TOKEN` starts none.
- CI failed on that commit only because of the summary freshness check
  (`summary: fail` in the action). Accepting a draft puts the summary
  behind (ADR 0058), so today every accept also needs a summary update or
  an ack. The draft commit before it passed. The redesign drops this
  check.
- The record has `status: stable` and
  `verified: [{by: human:JasperHG90, at: ...}]`. `kmctl check`,
  `kmctl check --no-drafts` and `okf validate --strict` all pass. The one
  warning is the summary freshness check, which the redesign drops.
- `at` is when the suggestion was posted (11:38:43), not when it was
  committed. The commit carries the real time.
- GitHub allows a suggestion only on a line in the PR's diff. A draft
  already on the default branch can't be accepted this way, and today's
  `check_drafts` (`checks.py:688`) fails a ready PR on any draft in the
  repository, not only the PR's.

## Conclusion

Accepting by suggestion works and needs no write token, bot commit or slash
command. The CI comment posts one suggestion per draft the PR adds or
edits. GitHub shows the changed lines above the comment, but not the whole
record, so the comment links the rendered file at the PR's head commit:
the person reads what they accept before they click. The draft check must look only at the PR's own drafts, so that every
draft it fails on can be accepted from the PR.
