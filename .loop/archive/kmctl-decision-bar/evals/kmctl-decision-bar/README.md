---
type: eval
title: 'Eval: kmctl-decision-bar'
description: 'Definition of done for kmctl-decision-bar: 7 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:29:25+00:00'
slug: kmctl-decision-bar
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: c929b039ec3e56548cf89bbf6e9caacbdd9dae76b4d6cb809475665dd3aad71e
  at: '2026-11-30T13:29:25+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: Every okf-bundle rule copy (Claude Code, Antigravity, this repo's .claude/rules) states the decision bar in exactly these words, the sentence the decision-quality gold set was labelled against: "A decision record is written only when a choice changes how the team builds software (process, architecture, conventions, the toolchain) and no code or lint already enforces it. A product feature, or a detail of one, is not a decision by itself."
  Fails when: any okf-bundle copy lacks that exact sentence, the OLD_RULES hash is stale, or the Antigravity copy is out of sync
- r2: The rules, the CI audit prompt and the three docs pages give one fix for a drifted stable decision: a dated ## Correction, YYYY-MM-DD section of one line per stale fact, or a superseding record; an accepted record's existing text is never rewritten. kmctl schema decision describes the dated section the same way, and kmctl decision supersede still writes its one-line section.
  Fails when: any okf-bundle copy, action/prompt.md, docs/tutorials/audit-your-repository-with-the-agent.md, docs/how-to/install-the-plugin-and-the-ci-action.md or docs/reference/commands.md gives a different fix, kmctl schema decision does not say one line per stale fact, or test_supersede fails
- r3: The CLAUDE.md block kmctl init writes and the session briefing carry the same bar, the old duty "Record each choice as a decision" is gone, and the briefing stays within its token budget.
  Fails when: the init block still holds "Record each choice as a decision" or lacks the bar sentence, or test_briefing_token_budget or test_briefing_rules_are_not_in_the_rule_files fails
- r4 (judgment): The decision-gaps skill's judging reference applies the bar; its labelled set relabels the 15 positives the bar drops (14 product features and ADR 0033), and the prototype's recall and precision are measured again with the prototype's own scripts and reported in its README.
  Fails when: judging.md still counts a product feature as a decision, the labels still mark those 15 as decisions, or the README's recall and precision are not recomputed from the relabelled set
- r5: A how-to page for people states the bar in the same words as the rules, and the how-to index lists it.
  Fails when: docs/how-to/decide-whether-a-choice-needs-a-decision-record.md is missing, its bar sentence differs from the rules', or kmctl check reports the index stale
- r6: kmctl check --base REF warns, and still exits 0, when a change rewrites an existing line of a status: stable decision; the warning names the fix. It stays silent for an appended Correction section, link rewrites by kmctl mv, the lines kmctl decision supersede writes, and drafts. The CI action's checks mode shows the warning and passes.
  Fails when: a rewritten stable line gives no warning or a nonzero exit, any of the four allowed changes gives a warning, the warning omits the fix, or the action fails on it
- r7 (judgment): A new decision record states the new bar, names the rejected alternative (keep recording each choice) and links ADR 0011; the bundle passes kmctl check and strict OKF validation.
  Fails when: no new decision record names the bar and the rejected alternative, kmctl check reports a finding, or strict OKF validation fails
