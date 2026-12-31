---
type: verdict
title: 'Verdict: docs-start-here reviewer round 1'
description: 'reviewer verdict for round 1 of docs-start-here: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T11:28:56+00:00'
slug: docs-start-here
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The page is accurate, short (747 words) and plain, and r1 passes. Almost
every claim matches the code and the existing docs. Two install details are
off: the page skips the GitHub access the private kmctl repository needs
(f1), and step 4's "every line should say ok" is false in common installs,
partly because the page asks for Antigravity trust after running doctor
(f2). Both are one-sentence fixes, so neither blocks.

## Checked

- Gates: re-ran `loopctl gate stamp` from the worktree. It came back
  green; see Notes.
- r1: ran its command from the worktree. test_docs.py passed with 21 tests,
  `kmctl check` printed "all checks passed", and the whole command exited 0.
  The page names only `kmctl update`, `kmctl doctor` and `kmctl accept`, all
  existing verbs in packages/kmctl/src/kmctl/__init__.py.
- r2, install: checked the CLI line, the apm.yml block, `--target`
  values and `kmctl update` after each `apm install` against
  docs/how-to/install-kmctl-with-apm.md. They match. `kmctl update` runs
  scaffold(), so doctor's init.okf and init.docs checks pass without a
  separate `kmctl init`. Checked doctor's statuses in doctor.py:228-245 and
  535-555 (f2). Checked the `bundle` and `kmctl` server prompt and the
  Antigravity trust step against the same how-to, and the CI step
  (`fetch-depth: 0`, `uses:`, a suggest job with `mode: suggest` and
  `pull-requests: write`, `ready_for_review` in the types) against
  install-the-plugin-and-the-ci-action.md:183-283.
- r2, capture: the decision bar, the "same change" rule and the
  product-feature exclusion match the Decisions section of the shipped
  okf-bundle rule word for word. Docs pages landing with their behaviour
  and naming `sources` match the docs-describe-what-exists and
  docs-front-matter constraints and write-docs/SKILL.md:44. Indexes kept
  current matches the briefing's "check when done (fix writes indexes)".
- r2, table: the Claude Code dialog and **Accept** button match
  mcp_server.py:308-362 (elicitation, refused without the capability). In
  Antigravity, `kmctl accept N` matches mcp_server.py:71 and the explainer.
  A draft PR is quiet: knowledge-ci.sh:24-31 adds `--no-drafts` only when
  the PR is not a draft, and suggest and pending skip draft PRs. Once a PR
  is ready, one suggestion comment per added draft, and the check fails
  until each draft is accepted or deleted, per the how-to and checks.py
  check_drafts with `--base`. Drafts already on main never fail, per
  knowledge-ci.sh:47 and ADR 0072. Review due only on request, per
  ADR 0070 and the explainer's step 6.
- r2, rules: "only you accept" matches accept.py's docstring, the CLI's
  `human:<id>` check and the elicitation-only MCP tool. "Only a filled-in
  record" matches accept.py `unfilled` (empty section, TODO/TBD/FIXME
  outside code), which every accept route calls, and checks.py
  check_unfilled_decisions, which fails the check.
- Consistency: docs/README.md lists the page outside the four folders, as
  the docs-layout rule asks, and the kmctl README links it. The front matter
  holds only description, stale_after and sources.

## Findings

- f1 (missing, not blocking): install-kmctl-with-apm.md "Before you start"
  and install-the-plugin-and-the-ci-action.md:212 both say the kmctl
  repository is private, so APM needs a token and Actions needs an access
  setting. start-here.md mentions neither, so a reader who follows only
  this page fails at `apm install`. One line in the prerequisites fixes it.
- f2 (docs, not blocking): doctor has three statuses and exits 0 on warn.
  "Every line should say `ok`" makes a person following the page treat a
  normal warn as a broken install. That happens to every Antigravity user,
  because the page runs doctor in step 4 and asks for trust in step 5. Say
  that no line should say `fail`, and move the trust step before doctor.

## Notes

- Gate stamp, re-run by me: lint, format, tests, integration and eval-row
  r1 all pass; "stamp green:
  072172fa1bba6be73f1f2a6f8f868015870c77d478c0c99dd3c649b36b064275".
- The ready row's "each added draft gets a comment quoting it" is true for
  a filled-in draft. An unfilled one gets a comment naming what is missing,
  and a fork PR gets nothing. The second rule covers the unfilled case well
  enough for one page.
- "Drafts already on main never fail your pull request" leaves out one
  edge: an unfilled draft on main fails `kmctl check` through
  check_unfilled_decisions (checks.py:1200). The page's second rule says an
  unfilled record fails the check, and the explainer uses the same wording,
  so I raise nothing.
