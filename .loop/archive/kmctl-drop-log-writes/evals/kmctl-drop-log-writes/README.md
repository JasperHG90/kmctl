---
type: eval
title: 'Eval: kmctl-drop-log-writes'
description: 'Definition of done for kmctl-drop-log-writes: 5 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:46:42+00:00'
slug: kmctl-drop-log-writes
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 167e6c855fb5785fd52c2f4e58a6f956ce44ef3185871fe373c69b44987723f4
  at: '2026-11-30T13:46:42+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: The library functions behind new, decision accept, decision supersede and mv, and kmctl init, leave an existing .okf/log.md byte for byte unchanged.
  Fails when: any of them changes an existing log by a byte
- r2: kmctl init on an empty repository writes no .okf/log.md, writes its first decision without error, and still writes the union merge lines in .gitattributes.
  Fails when: init writes a log, fails on the first decision, or drops the union merge lines
- r3: No kept verb's help or --json names a log line, and the okf-bundle rule copies replace the lifecycle-log constraint with one saying kmctl writes no log and git history is the record.
  Fails when: a help or --json output names a log line, or a rule copy still holds the-log-records-lifecycle-events-only
- r4: No docs page, the package README or a shipped skill says a kmctl verb or init writes to .okf/log.md; the handoff skill says kmctl writes the front matter and index entry only; kmctl check passes.
  Fails when: a grep over docs/, packages/kmctl/README.md and packages/kmctl/apm/ finds such a sentence, or kmctl check fails
- r5 (judgment): A new decision record supersedes ADR 0049 and says what of ADR 0051 (the union merge) stays; the overview and the summary name no log line.
  Fails when: the record is missing, ADR 0049 is not superseded, or the overview or summary still describes kmctl's log lines
