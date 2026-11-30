---
type: eval
title: 'Eval: kmctl-accept-by-suggestion'
description: 'Definition of done for kmctl-accept-by-suggestion: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:42:11+00:00'
slug: kmctl-accept-by-suggestion
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 351a9add6f30ea14d90889e4453a426be520d0642c5c07bbfcf0d6d6ede18fb3
  at: '2026-11-30T13:42:11+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl check --no-drafts --base REF fails only on draft decisions the branch adds since REF; a body edit to a draft already on the base does not fail; without --base every draft fails, as today; when git cannot compare with REF the check refuses with a fix rather than falling back to every draft; the action passes --base origin/$GITHUB_BASE_REF on a ready pull request.
  Fails when: a base draft fails a branch that only edits it, an added draft passes, no-base behaviour changes, an unreadable base silently checks every draft, or the action omits --base on a ready pull request
- r2: A draft already on main never fails an unrelated pull request: with main holding a draft, a branch that changes only other files passes kmctl check --no-drafts --base origin/main and the action with drafts: fail-when-ready, and so does a branch that runs kmctl mv on an unrelated concept and so rewrites a link inside the base draft.
  Fails when: either branch gets a draft finding from the check or a failure from the action
- r3: The accept function returns the accepted text (status: stable plus a verified entry) without writing it, and those bytes equal what kmctl decision accept writes for the same record, person and time, including a CRLF record.
  Fails when: the returned text differs from the written file by any byte, or the function writes the file
- r4: The action's suggest mode posts one Commit suggestion per draft the pull request adds, or base draft whose status line is in the diff, naming human:<PR author login>, quoting the record's Decision sentence (or its description for an old record) and linking the rendered file at the head commit; applying the suggestion gives the accept function's bytes; a second run on the same head posts nothing, an outdated comment is reposted, a fork pull request gets a notice and no post, and an added draft whose lines are outside the diff gets a file comment naming the CLI.
  Fails when: with a fake gh, any of those cases posts the wrong thing, posts twice, posts on a fork, or the applied suggestion differs from the accept function's bytes
- r5 (judgment): On one live pull request in this repository, clicking Commit suggestion on the posted suggestion makes a commit by the person that starts CI, and CI passes.
  Fails when: no live pull request shows the suggestion, the commit is not the person's, CI does not run on it, or CI fails
- r6: The docs say how to accept a draft from the pull request and how to require the check with branch protection; the explainer names the Commit suggestion path; a new decision record changes ADR 0050, names the spike, and says the check fails only on drafts a pull request adds; kmctl check and strict OKF validation pass.
  Fails when: any of those docs or the record is missing or says otherwise, or kmctl check fails
