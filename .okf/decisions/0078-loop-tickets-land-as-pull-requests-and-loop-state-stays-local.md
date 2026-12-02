---
type: decision
title: "ADR 0078: Loop tickets land as pull requests and loop state stays local"
description: "loopctl lands each ticket by pushing land/SLUG and opening a pull request, and .loop/ is gitignored instead of committed to main."
tags: [decision]
generated:
  by: process:kmctl/1.0.0
  at: 2026-12-02T08:30:01Z
status: stable
sources:
  - resource: ".gitignore"
verified:
  - by: human:JasperHG90
    at: 2026-12-02T09:09:24Z
---

# ADR 0078: Loop tickets land as pull requests and loop state stays local

<!-- Write for a teammate who has 30 seconds. Use short words and the active voice. Use a plain word where one works, not jargon. Do not hedge. Put one idea in each sentence. The title is the decision as a sentence. Keep the body to 200 words and the description to 25: kmctl check warns past those, and again past 400 and 40. Put detail in a linked prototype or the pull request. -->

## Context

loopctl merged each finished ticket straight into local `main` and committed its state as `loop:` commits. `.loop/` held 6,553 tracked files, and main had drifted 14 state commits away from origin, so it could not fast-forward. Ticket work reached GitHub without a pull request or CI run.

## Decision

We chose `land = "pr"` in `.loop/config.toml`, with `.loop/` gitignored, over local merges with committed state, because every ticket should go through a pull request and CI, and loop state is one person's bookkeeping, not project history.

## Consequences

- `loopctl ticket land` pushes `land/SLUG` and opens a pull request; it never moves `main`.
- `.loop/` (tickets, plans, evals, verdicts, config) lives only in the operator's clone and is not backed up by git.
- loopctl makes no `loop:` state commits.

<!-- When this record replaces another, the supersede tool adds a last ## Supersedes section; do not write it by hand. Once the record is accepted, a stale fact gets a dated line under ## Corrections: - YYYY-MM-DD: <fact>. -->
