---
type: eval
title: 'Eval: correct-stale-adrs'
description: 'Definition of done for correct-stale-adrs: 2 row(s).'
tags:
- eval
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T15:41:28+00:00'
slug: correct-stale-adrs
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 7f46c70eb52b32e0aa8b19caab0021e29601d2a806a81ef74ec2ffc746c20c1c
  at: '2026-12-07T15:41:28+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: Each of ADR 0025, 0035, 0047, 0051, 0068, 0069, 0070 and 0072 has a line starting '- 2026-12-07:' under a ## Corrections heading, 0035's sources no longer name the three deleted Hermes files, review_due gives no notice for 0035, and kmctl check --base origin/main passes with no rewrite.
  Fails when: any record lacks the dated correction, 0035 still names a deleted file, review_due notices 0035, or check fails or reports a rewrite
- r2 (judgment): Each correction states a fact the code bears out (verb names, file paths, the split suggestion, the setup line's docs note, .loop/ being untracked, kmctl init adding the gitattributes lines), no accepted record's existing body line changed, and the hook comments say --fix writes the docs and .okf/ indexes and marks superseded records.
  Fails when: a correction is wrong against the code, an existing body line changed, or a hook comment still describes less than --fix writes
