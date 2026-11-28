---
type: eval
title: 'Eval: audit-required-status'
description: 'Definition of done for audit-required-status: 8 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T09:44:53+00:00'
slug: audit-required-status
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: 3b738a1c20be98dcabf7f9ec5076f3cba181f398e42f07f4e3e171540029a0e4
  at: '2026-11-28T09:44:53+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: agent.py status SHA STATE --url URL posts the commit status audit on SHA with that state, a description per state and the target URL
  Fails when: the call is missing, or a field is wrong
- r2: agent.py status refuses a state other than pending, success or failure
  Fails when: another state is posted
- r3: the pending workflow runs on pull_request with only statuses: write, no checkout and no secret, guards on a same-repository pull request, names no job audit, and posts audit pending on pull_request.head.sha with a link to the knowledge-audit workflow
  Fails when: another permission, a checkout, a secret, no guard, a job named audit, the merge commit, or a wrong status call
- r4: the audit workflow's publish job has statuses: write and posts success or failure on the resolved head from the audit job's result; its commands parse with the real parser
  Fails when: the permission or the status step is missing, the state ignores the audit result, or a command fails to parse
- r5: the action's pending mode posts the pending status, and publish mode sets success or failure from audit_result on head
  Fails when: either mode skips the status or reads the wrong input
- r6: the starter writes the pending workflow with pr_audit and not without, pinned to kmctl_ref, with statuses: write declared, no job named audit and a same-repository guard; its publish job declares statuses: write and passes the audit result and head
  Fails when: the file is missing or present wrongly, unpinned, a permission is missing, a job is named audit, or the publish inputs are missing
- r7: the how-to names the pending workflow, the audit commit status and its Details link; ADR 0061's last Correction says a required check reads the audit status
  Fails when: a page or record lacks it
- r8: the repository's hooks pass on every file
  Fails when: prek run --all-files exits nonzero
