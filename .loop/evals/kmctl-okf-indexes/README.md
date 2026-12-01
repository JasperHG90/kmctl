---
type: eval
title: 'Eval: kmctl-okf-indexes'
description: 'Definition of done for kmctl-okf-indexes: 5 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:47:03+00:00'
slug: kmctl-okf-indexes
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: af9074b044232bc0d9dbd024ab7a93127cc61769fa167d98821b69923bb31737
  at: '2026-11-30T13:47:03+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl check --fix rewrites each .okf/ section index.md with one entry per concept in the form kmctl new writes, fixes an index holding git conflict markers in one run, and changes nothing on a second run; kmctl check without --fix still fails on an index that disagrees with its folder.
  Fails when: an entry is missing or in another form, a conflicted index is not fixed in one run, a second run changes anything, or check without --fix passes a stale index
- r2: A deprecated decision whose body holds a "Superseded by [ADR N](...)" line keeps " (superseded by ADR N)" in its generated index entry, a record without the line gets no marker, and kmctl decision supersede followed by kmctl check --fix leaves the index unchanged.
  Fails when: a marker is lost or added wrongly, or supersede then check --fix changes the index
- r3: kmctl check --base REF reports a branch decision whose number REF gives to another file and prints the exact kmctl mv OLD NEW to the next number free on both sides; the same-number finding after a merge names that command for the record the base lacks; the CI action passes --base origin/$GITHUB_BASE_REF on a pull request.
  Fails when: a clash is not reported before the merge, the printed command is not exact or points at a taken number or the wrong record, or the action omits --base on a pull request
- r4: Running kmctl check --fix on this repository's .okf/ keeps every superseded marker (7 today) and passes kmctl check.
  Fails when: the regenerated .okf/decisions/index.md has fewer superseded markers than deprecated records with a Superseded-by line, or kmctl check fails
- r5: The okf-bundle rule copies (Claude Code and Antigravity), the kmctl check reference, the manifesto and the overview say kmctl check --fix writes the .okf/ section indexes and document --base and the clash fix; every Depicts id resolves.
  Fails when: any of them still says --fix leaves .okf/ alone, --base is undocumented, tests/test_rules.py or test_docs.py fails, or a Depicts id does not resolve
