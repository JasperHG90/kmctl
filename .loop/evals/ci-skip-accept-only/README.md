---
type: eval
title: 'Eval: ci-skip-accept-only'
description: 'Definition of done for ci-skip-accept-only: 5 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T11:57:54+00:00'
slug: ci-skip-accept-only
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 2af4e40fe5a4f05c35d06431c9228edde4ef7e7506e74ee36a06818314bd28ad
  at: '2026-12-02T11:57:54+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: scripts/accept_only.py says skip for a pull request push whose commits back to the newest ancestor with green kmctl, kmaudit, repo and starter jobs, tested against the same base commit as this push, each change only .okf/decisions/ records, each record's new text equal to kmctl.accept.accepted_text of its old text for the verified entry the commit added (one record, several records, CRLF line endings, two accept commits in a row).
  Fails when: any of those accept-only cases gets run instead of skip
- r2: scripts/accept_only.py says run when a commit changes a record's body or any other field, sets a status other than draft to stable, adds a verified entry that is not human:, changes any file outside .okf/decisions/, when the ancestor's test jobs failed, were skipped or never ran, when the green run tested against a different base commit, or when the walk passes its cap.
  Fails when: any of those cases gets skip
- r3: ci.yml has a changes job that runs scripts/accept_only.py on pull requests only, with actions: read; kmctl, kmaudit, repo and starter need prek, not knowledge, and run unless it says skip; prek, knowledge and suggest do not depend on it.
  Fails when: the changes job is missing, runs on push to main, lacks actions: read, a test job needs knowledge or ignores its answer, or prek, knowledge or suggest waits on it
- r4: The required tests job passes when kmctl, kmaudit and repo succeeded, or when they were skipped because the changes job said skip, and fails otherwise.
  Fails when: the tests job passes on a skip the changes job did not ask for, or fails on an accept-only skip
- r5: A draft decision record says why the test jobs need prek rather than knowledge and why accept-only pull request pushes skip them rather than using paths-ignore or skipping knowledge, and .okf/architecture/overview.md's CI section says when the test jobs are skipped; kmctl check passes.
  Fails when: no draft record covers the choice, the CI description does not mention the skip, or kmctl check fails
