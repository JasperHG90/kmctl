---
type: eval
title: 'Eval: kmctl-cut-ceremony'
description: 'Definition of done for kmctl-cut-ceremony: 7 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:46:31+00:00'
slug: kmctl-cut-ceremony
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 69a703e42c98a709d3649d0dd26d3974c0082e6339f726136867c282264c5264
  at: '2026-11-30T13:46:31+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl verify is gone: kmctl --help lists no verify verb, no module imports kmctl.verify, and outside_verify, _block and _PERSON live in kmctl.verified, which summary.py, review_due.py and accept.py import.
  Fails when: kmctl --help lists verify, any module imports kmctl.verify, or kmctl.verified is missing one of the three names
- r2: kmctl review due compares every page with its own last commit and ignores verified: a page with no verified entry is not due for that; a page whose source changed after its last commit is due, including one with an old verified entry, and an edit to the page clears it; nothing is listed as edited after verification; --base keeps working; the Next: line names no kmctl verify.
  Fails when: a page is due only for lacking verified, a source-changed page is not due, an edit does not clear it, the reason edited after verification appears, --base breaks, or the Next: line names verify
- r3: kmctl review due never lists .okf/summary.md with concepts changed, with or without --base, and still lists it for stale_after passed or a changed source.
  Fails when: the summary is listed with concepts changed, or is not listed for stale_after passed or a changed source
- r4: The accept library function changes only the status line to stable and adds verified [{by: human:<id>, at}], writes no log line, refuses a non-draft and a by that is not human:<id>, and leaves a record kmctl check and strict OKF validation pass; kmctl decision accept defaults --by to human: plus the gh api user login and refuses with the --by fix when gh gives none.
  Fails when: accept changes any other line, writes a log line, accepts a non-draft or a bad by, the default by is not the gh login, or a missing gh login does not refuse with the fix
- r5: No shipped rule (Claude Code and Antigravity copies), skill, briefing text, CI script, prompt or PR comment names kmctl verify; the rules say accept writes verified and review due compares a page with its own last commit; the briefing's lead rule follows review due instead of a missing verified entry, and the briefing stays within budget; the Trust paragraph says verified comes from accepting a decision.
  Fails when: the grep test finds kmctl verify in a shipped surface, the briefing still calls an unverified page a lead, the token budget test fails, or the rule tests fail
- r6: No docs page or the package README names kmctl verify; the accept reference names --by, its gh default and the verified entry; the review due reference drops unverified, edited after verification and concepts changed; kmctl check passes.
  Fails when: a grep over docs/ and packages/kmctl/README.md finds kmctl verify, the references say otherwise, or kmctl check fails
- r7 (judgment): Two new decision records: one supersedes ADRs 0006, 0023, 0055 and 0059 and says trust in a page comes from review due; one supersedes ADRs 0050 and 0052, restating what of 0050 stays; the manifesto, overview diagram and summary drop verify, and every Depicts id resolves.
  Fails when: a record is missing, an ADR is not superseded, the manifesto, diagram or summary still describes verify, or a Depicts id does not resolve
