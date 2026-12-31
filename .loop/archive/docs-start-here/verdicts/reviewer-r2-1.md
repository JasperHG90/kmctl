---
type: verdict
title: 'Verdict: docs-start-here reviewer round 2'
description: 'reviewer verdict for round 2 of docs-start-here: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T11:42:44+00:00'
slug: docs-start-here
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

A narrow round. f2 is fixed. f1 is half fixed: the APM token line is right,
but the new sentence says the Actions access setting lives in the reader's
own repository, when the how-to puts it in the kmctl repository. That is a
one-phrase fix I trust without a second look, so the label is fix. Nothing
outside the two findings changed.

## Checked

- Round trees: `git diff refs/loop/docs-start-here/r1 refs/loop/docs-start-here/r2`
  touches only docs/start-here.md (8 lines added, 4 removed), all in the
  prerequisites paragraph and steps 4-5. The worktree's index tree
  (4e5f3b84) equals the r2 ref.
- f1 against docs/how-to/install-kmctl-with-apm.md:49-53: APM reads
  `GITHUB_APM_PAT` or a `gh auth login` token. The page matches. Against
  docs/how-to/install-the-plugin-and-the-ci-action.md:212-214: "its Actions
  access setting" means the kmctl repository's. The page says "your
  repository's". That is wrong.
- f2 against packages/kmctl/src/kmctl/doctor.py: there are only two ways to
  get a warn, `_tool` for a harness CLI missing from PATH (line 243) and
  `antigravity.trust` (line 554). Both belong to a harness, and warns fail
  nothing (lines 91-120). "No line should say fail; a warn line ... needs
  no action unless you use that harness" holds for both. The session and
  trust step now comes before doctor (steps 4 and 5). A trust given in the
  Antigravity IDE still warns, but the warn's own detail says doctor cannot
  see IDE trust, and the page says a warn line explains what it noticed.
  That is enough.
- r1: ran its command from the worktree. test_docs.py passed 21 tests,
  `kmctl check` printed "all checks passed", exit 0.
- Gates: `loopctl gate stamp` from the worktree passed lint, format,
  tests, integration and eval-row r1: "stamp green:
  704a9d539a5260f90b2bc67b3376dad01cf689119e4601c33e087ab86c90971c".

## Findings

- f1 (open, docs, not blocking): docs/start-here.md:26-27. Change "your
  repository's Actions access setting must allow kmctl's action" to say
  the kmctl repository's Actions access setting must allow your repository,
  as install-the-plugin-and-the-ci-action.md:212-214 says. The APM part
  is correct.
- f2 (resolved): docs/start-here.md:45-48. The session and trust step is now
  step 4 and doctor is step 5, with "No line should say `fail`". This
  matches doctor.py's three statuses and its two harness-tied warns.
