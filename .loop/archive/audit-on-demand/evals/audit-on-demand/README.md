---
type: eval
title: 'Eval: audit-on-demand'
description: 'Definition of done for audit-on-demand: 11 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T19:48:54+00:00'
slug: audit-on-demand
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: a89358cbe3691d3fbde02836d7284799f16ed0c6d2b856b2535a4baff80dcea0
  at: '2026-11-27T19:48:54+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: agent.py previous --resolve SHA writes the pull request's number, base branch and head to GITHUB_OUTPUT for an open, ready, same-repository pull request whose head is SHA
  Fails when: an output is missing or wrong
- r2: agent.py previous --resolve exits 2 (a usage error) naming the reason for a closed, draft, fork or stale pull request, and fetches nothing
  Fails when: such a pull request passes, the reason is missing, or a report is downloaded
- r3: audit mode runs on workflow_dispatch with a base input and refuses it without one
  Fails when: dispatch without base runs, or with base is refused
- r4: on a dispatch the agent step passes --base origin/BASE and --head HEAD from the inputs, and on a pull request from the event
  Fails when: either source is ignored
- r5: publish and previous take pr from the input on a dispatch; previous mode resolves on a dispatch and exposes pr, base and head as action outputs
  Fails when: pr is not read from the input, or an output is missing
- r6: every agent command action.yml builds parses with the real parser
  Fails when: a step passes a flag the agent rejects
- r7: this repository's workflow triggers on workflow_dispatch only with a required pr input; the previous job resolves and exposes outputs the audit and publish jobs read; only previous and publish hold a token; its commands parse
  Fails when: another trigger, no pr input, an output not wired, a token in the audit job, or a command fails to parse
- r8: the starter's pr_audit workflow triggers on workflow_dispatch only with a required pr input and wires the previous job's outputs into audit and publish
  Fails when: the rendered workflow differs
- r11: a refused dispatch leaves a failed audit check, never a skipped one: in this repository's and the starter's workflows the audit job runs on !cancelled() and its first step fails unless needs.previous.result is success; publish runs only after a successful previous job; no job carries the pull_request same-repository condition; the starter's key check fails without AUDIT_API_KEY
  Fails when: the audit job can skip, its gate passes after a failed previous job, publish runs after one, a job keeps the same-repository condition, or the starter skips without the key
- r9: the how-to names workflow_dispatch, --ref, -f pr= and the required check; the starter how-to names workflow_dispatch; ADR 0061 is a draft; ADR 0060's last Correction links it
  Fails when: a page or record lacks it
- r10: the repository's hooks pass on every file
  Fails when: prek run --all-files exits nonzero
