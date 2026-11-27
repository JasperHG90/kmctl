---
type: eval
title: 'Eval: audit-severity-threshold'
description: 'Definition of done for audit-severity-threshold: 8 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-27T15:06:09+00:00'
slug: audit-severity-threshold
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: 552456cece6b71890302cefa22407b698842ef0530a0c83c861ba9b73a8fd511
  at: '2026-11-27T15:06:09+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: publish with a report of only low findings and no --min-severity posts one comment listing them
  Fails when: no comment is posted, or a finding is missing from it
- r2: the action's min_severity input defaults to low, and the publish step passes it
  Fails when: the default is another severity, or the step drops it
- r3: this repository's knowledge-audit workflow does not pass --min-severity high
  Fails when: the publish command still sets high
- r4: the system prompt rates a claim the code contradicts high and keeps medium for probably wrong or not checkable
  Fails when: the rubric lacks either
- r5: ADR 0057 and ADR 0060 each end with a new Correction: 0057's last Correction names okf-vs-change, AUDITS and action/prompts/ as gone; 0060's last Correction states the comment's min_severity threshold
  Fails when: either Correction is missing or does not name what it fixes
- r6: the tutorial says ADR 0046 comes into scope through its packages/kmctl/ folder source, not by naming candidates.py
  Fails when: the tutorial still says three pages name candidates.py
- r8: no live page states min_severity's default as high or says the comment posts only when a finding is high, and the tutorial's rubric sentence reads "`high` for a claim the code contradicts" instead of the old "for something wrong that someone must fix"
  Fails when: the install how-to, the architecture overview or the tutorial still says so, or the tutorial keeps the old rubric
- r7: the repository's hooks pass on every file
  Fails when: prek run --all-files exits nonzero
