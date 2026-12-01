---
type: eval
title: 'Eval: audit-keeps-state'
description: 'Definition of done for audit-keeps-state: 13 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T19:04:47+00:00'
slug: audit-keeps-state
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: e5f2e1f09fa1dfecfd01800e7444059db2fc486d11aa9448fe1de6802c8672a4
  at: '2026-11-27T19:04:47+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: run --previous lists the earlier findings by id (e1, e2, ...) with the commit they were made at in the prompt
  Fails when: an earlier finding, its id or the commit is missing from the prompt
- r2: the validator sends back a report that leaves an earlier id neither carried by a finding nor listed as fixed
  Fails when: such a report is accepted
- r3: the validator sends back a new finding on a page whose page and sources did not change since the previous commit, and accepts one on a changed page
  Fails when: a new finding on an unchanged page is accepted, or one on a changed page is sent back
- r4: a previous report whose commit is not in history, or that records no commit, is ignored, with a note on stderr and in the summary
  Fails when: the run fails, uses the report, or says nothing
- r5: report.json records the head commit given by --head (HEAD without it) and the fixed earlier ids; the comment opens with the fixed, still open and new counts, lists the fixed titles and marks still-open findings
  Fails when: a field, a count, the fixed list or the mark is missing
- r6: a run with no previous report renders as before, with no delta
  Fails when: a run without --previous shows a delta or fails
- r7: agent.py previous --pr N downloads the agent-report of the run the audit comment links, and writes nothing and exits 0 without a comment or a link
  Fails when: the report is not downloaded, or a missing comment or link fails or writes a file
- r8: the action's previous mode runs agent.py previous and uploads previous-report, and audit mode passes --previous only when previous-report arrived and --head with the pull request's head commit
  Fails when: the mode or upload is missing, --previous is passed without a report or dropped with one, or --head is missing
- r9: every agent command action.yml builds, previous and publish included, parses with the real parser
  Fails when: a step passes a flag the agent rejects
- r10: this repository's workflow has a previous job with pull-requests: read and actions: read, and an audit job that needs it, downloads previous-report and holds no token; its agent commands parse with the real parser
  Fails when: a permission, the dependency or the download is missing, the audit job holds a token, or a command fails to parse
- r11: the starter's pr_audit workflow has the same previous job and permissions
  Fails when: the rendered workflow lacks the previous job, its permissions, or the audit job's dependency
- r12: the how-to names the previous mode, actions: read and the fixed, still open and new delta; ADR 0060's last Correction says the reread starts from its previous report
  Fails when: a page or record lacks it
- r13: the repository's hooks pass on every file
  Fails when: prek run --all-files exits nonzero
