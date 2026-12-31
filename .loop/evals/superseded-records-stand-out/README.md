---
type: eval
title: 'Eval: superseded-records-stand-out'
description: 'Definition of done for superseded-records-stand-out: 7 row(s).'
tags:
- eval
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T11:23:21+00:00'
slug: superseded-records-stand-out
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 87096c5bf653dabb11e345a7e5a6a87c9cedf4626abc55485822211585e4e13c
  at: '2026-12-07T11:23:21+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl supersede writes the old record's superseded-by line directly under its # title (a part supersede words it for the part), sets status deprecated, and kmctl check --base on the result reports no rewrite.
  Fails when: the line is not the first body line under the title, is still written only under ## Corrections, or check_rewrites reports the old record
- r2: kmctl check --fix adds the top superseded-by line to a deprecated record that names its replacement only at its end (old-style line or dated Corrections line), keeps the old line, and a second run changes nothing.
  Fails when: the top line is missing after --fix, the old line is removed, or a second --fix changes any byte
- r3: supersede and check --fix start the old record's description with 'Superseded by ADR N.' exactly once.
  Fails when: the description lacks the prefix, or holds it twice after a second run
- r4: Each decisions index lists live records first and deprecated ones under a ## Superseded heading; check --fix writes it the same way twice, and check still passes an index in the old flat order (it judges which entries are listed, not their order).
  Fails when: a deprecated entry sits above ## Superseded, a live one below it, a rerun changes the file, or check fails an old flat index
- r5: kmctl's SessionStart briefing tells agents that a record with status deprecated is superseded and to act on the record its top line names, in a rendered line of at most 80 characters, and the worst-case briefing stays within TOKEN_BUDGET, which does not rise.
  Fails when: the rule is missing, its line is over 80 characters, TOKEN_BUDGET changed, or the worst-case briefing goes over it
- r6: This repository's 25 deprecated records each carry the top line and the description prefix, .okf/decisions/index.md lists them under ## Superseded, and kmctl check plus the full kmctl test suite pass.
  Fails when: any deprecated record lacks the top line or prefix, the index mixes them in, or check or a test fails
- r7 (judgment): A decision record says where supersession marks go (under the title, and in the description) and that kmctl's tools may add them to an accepted record; the okf-bundle rule copies and docs/reference pages say the same.
  Fails when: the record is missing, or the rule or docs still say the superseded-by line is the record's last
