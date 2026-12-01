---
type: eval
title: 'Eval: kmctl-short-decisions'
description: 'Definition of done for kmctl-short-decisions: 10 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T20:55:01+00:00'
slug: kmctl-short-decisions
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 5f9e80415db5b3302d50a4abdfb18ed1b248e2e8e7c7056c5e249396de137b5d
  at: '2026-11-30T20:55:01+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl new decision writes the short shape: a Context section asking for at most three sentences, a Decision section asking for one "We chose X over Y because Z" sentence with an optional "Also rejected: A, because ...; B, because ..." line that gives each further rejected option a short reason, a Consequences section asking for at most three bullets, a note that the supersede tool writes an optional last ## Supersedes section, and a plain-language comment; kmctl schema decision names the shape and the caps.
  Fails when: a freshly created decision lacks any of the three section comments or the plain-language comment, the Decision comment does not ask for a reason on each further rejected option, the template asks the writer to type a supersedes line by hand, or kmctl schema decision does not name the shape and the 200/400 and 25/40 caps
- r2: Every okf-bundle rule copy (Claude Code, Antigravity, this repo's .claude/rules) and the decision template carry the same plain-language rule sentences for decision records.
  Fails when: any okf-bundle copy or the template lacks the rule sentences, or the Antigravity copy is out of sync
- r3: kmctl check warns on a new decision whose body is over 200 words or whose description is over 25 words, and errors when they are over 400 or 40; the message names the count, the cap and the fix.
  Fails when: a new 250-word body or 30-word description gives no warning, a new 450-word body or 45-word description gives no error, or a message omits the count, the cap or the fix
- r4: The caps judge new records only: a record already on the base that a branch accepts, supersedes, gives a Correction, or edits in its body or description gets no length finding; Correction sections and HTML comments do not count toward the cap, while an "Also rejected" line and an ## Amended section do.
  Fails when: any edit to a 900-word base record produces a length finding, or the word count includes Corrections or HTML comments, or leaves out an Also rejected line or an Amended section
- r5: Without --base, kmctl check treats untracked or newly staged decision records as new and a committed one, edited or not, as existing.
  Fails when: an untracked or newly staged long record gives no error, or a committed long record gives a finding
- r6: The CI action passes --base origin/$GITHUB_BASE_REF to kmctl check on every pull_request run, whatever the drafts input, and passes none on a push.
  Fails when: a pull_request run with drafts: pass (or another mode) runs kmctl check without --base, or a push run passes --base
- r7: kmctl init in a fresh git repository writes a first decision in the short shape that kmctl check passes with no decision-length finding, and the get-started tutorial's sample decision follows the shape.
  Fails when: kmctl check after kmctl init reports a decision-length finding, or the first decision's Decision section is not one "We chose ... over ... because ..." sentence
- r8: A docs reference page states the shape and the caps and says the caps check new records only; the new decision record passes the caps, and the bundle and docs pass kmctl check and strict OKF validation.
  Fails when: the reference page is missing or does not say the caps check new records only, kmctl check reports any finding, or strict OKF validation fails
- r10: A decision record's shape is Context, Decision, Consequences, then the optional ## Supersedes and ## Corrections sections in that order; a stale fact gets a dated line '- YYYY-MM-DD: <fact>.' under ## Corrections, which the schema, the rule copies, the audit prompt and the docs all say; old records' dated ## Correction headings still pass kmctl check; the length caps skip both optional sections.
  Fails when: kmctl schema decision lists another order or no Corrections format, a rule copy, the prompt or a docs page still says to add a dated Correction heading, an old record's heading fails kmctl check, or words under either optional section count toward a cap
- r9 (judgment): Records the new template produces read as plain language a teammate can take in within 30 seconds: short words, active voice, no hedging, one idea per sentence.
  Fails when: the reviewer finds the template's guidance, the rule text or the new decision record written in jargon, hedged, or longer than the shape asks
