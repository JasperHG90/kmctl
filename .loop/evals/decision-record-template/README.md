---
type: eval
title: 'Eval: decision-record-template'
description: 'Definition of done for decision-record-template: 10 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-04T09:11:44+00:00'
slug: decision-record-template
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: 1c789de9682d58bb51af7f8043426d22e01233b60214a9f57a3b689dedeca8bd
  at: '2026-12-04T09:11:44+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl's new tool writes a decision with related: [] in its front matter and the body sections Context with ### Who this affects, Decision, Consequences with ### What becomes easier, ### What becomes harder and ### Risks we accept, then Revisit when, each with its comment, and no callout or Related work section.
  Fails when: a section or subsection is missing, out of order or lacks its comment, related: [] is missing, or a callout or Related work section is written
- r2: The Decision comment asks, in order, for what we decided, why, and why over the alternatives, one or two sentences each, then each requirement as its own bullet in the bold-capital RFC 2119 key words as RFC 8174 reads them.
  Fails when: the comment does not list the three parts in order, or does not name RFC 2119, RFC 8174 or any of MUST, MUST NOT, SHOULD, SHOULD NOT, MAY
- r3: kmctl accept refuses a record whose Who this affects, Revisit when or any Consequences subsection holds only comments, and accepts one where all are filled.
  Fails when: an empty Who this affects, Revisit when or Consequences subsection is accepted, or a filled record is refused
- r4: decision-length passes new 450- and 500-word records, warns naming the 500-word cap at 550 words and the 700-word cap at 750, and never fails without --strict; Supersedes and Corrections do not count; description caps stay 25 and 40.
  Fails when: a 450- or 500-word record warns, 550 or 750 words do not warn with the right cap, Supersedes or Corrections words count, or the description caps change
- r5: kmctl schema decision lists Context, Decision, Consequences and Revisit when, and its description states Who this affects, the 500 and 700 caps and the RFC 2119 key words.
  Fails when: the schema's sections or description still state the old shape or caps
- r6 (judgment): The okf-bundle rule (claude and antigravity sources and both installed copies), the length warning's fix text, docs/reference/decision-records.md, docs/reference/commands.md, docs/how-to/decide-whether-a-choice-needs-a-decision-record.md, docs/tutorials/get-started-with-kmctl.md and the kmctl check help state the new shape, the 500-word target and the RFC 2119 key words, with no 200/400 cap left.
  Fails when: any of them still states the 200/400 caps or the old three-section shape, or contradicts the template
- r7 (judgment): A draft decision record written in the new template supersedes ADR 0073, names the related front matter field as the kmctl extension invariant I4 requires, and ADR 0073 is not otherwise edited.
  Fails when: no draft ADR supersedes 0073, the new ADR does not follow the new template or does not name the related field, or 0073's existing text is rewritten
- r9: kmctl init writes ADR 0001 in the new template, filled in, with Who this affects, and agent-file duty text naming Context with Who this affects, Decision, Consequences, Revisit when and the 500-word aim; this repo's AGENTS.md (and CLAUDE.md, its symlink) carry the same text.
  Fails when: init's first decision lacks a new section or subsection, fails accept's filled-in check, or the duty text names the old shape
- r10: A decision's related front matter field is an allowed kmctl extension in the schema; kmctl check fails an entry without a leading / or that does not exist inside .okf/ (a / or ../ escape fails) (check related) and passes real ones; the mv tool rewrites an entry that points at the concept it moves.
  Fails when: the schema lacks related, a missing or non-/ entry passes check, a real entry fails, or mv leaves an entry pointing at the old path
- r8: All gates pass.
  Fails when: just lint, just test or kmctl check fails
