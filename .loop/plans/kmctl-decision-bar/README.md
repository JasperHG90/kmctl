---
type: plan
title: 'Plan: kmctl-decision-bar'
description: Raise the bar for decision records in the rules, init block, briefing, skills and a docs how-to, and keep accepted records as written.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T11:49:29+00:00'
slug: kmctl-decision-bar
epic: kmctl-structure-only
depends_on:
- kmctl-decision-quality
- kmctl-okf-indexes
priority: null
schema_version: '2.0'
---

# kmctl-decision-bar

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

Rewrite the knowledge rules kmctl ships, and this repository's own copy, so
an agent writes a decision record only when a choice changes how the team
builds software (process, architecture, conventions, the toolchain) AND no
code or lint already enforces it. A product feature, or a detail of one, is
not a decision by itself. Procedure and code-level detail (such as "use arrow
functions") go into a skill or a lint. An accepted record's existing text
is never rewritten to fit a pull request. When a fact it states goes stale
(a path, a count, a SHA), the fix is a dated `## Correction, YYYY-MM-DD`
section, the form `kmctl decision supersede` already writes and the decision
schema already allows, holding one line per stale fact that names the fact
and its new value: no essay. The 35 records that already carry Correction
sections are left as they are; the rule governs new ones (review finding p4,
plan round 2). When
the decision itself changes, the fix is a new, superseding record. Records
written in the short shape (`kmctl-short-decisions`) hold fewer such facts,
so fewer Corrections arise. The CI audit prompt (`action/prompt.md`) and the
three docs pages that describe a drift fix say the same (review finding p1,
plan round 1). kmctl's CI action adds a report-only note when a pull request rewrites
the body of an accepted decision. This is item 6 of the epic's proposal
(.okf/proposals/kmctl-structure-only.md, not yet committed), decided by the
maintainer.

This ticket owns WHEN a record is written. How a record reads (its shape, the
plain-language rule, word caps) belongs to the sibling ticket
`kmctl-short-decisions`, so this plan adds no shape or length rule. Rule
copies are for Claude Code and Antigravity only; OpenCode is no longer a
target.

The bar goes, in one sentence worded the same way everywhere, into the
`okf-bundle` rule (the Claude copy
`packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, the
Antigravity copy written from it by `scripts/sync_antigravity_rules.py`, and
`.claude/rules/okf-bundle.md`), the CLAUDE.md block `kmctl init` writes
(`BLOCK` duty 1 and the first decision's Consequences in
`packages/kmctl/src/kmctl/scaffold.py`), the briefing's routing line for
`decisions/` in `packages/kmctl/src/kmctl/briefing.py`, the skills that judge
when a choice is a decision
(`packages/kmctl/apm/.apm/skills/decision-gaps/references/judging.md`,
`packages/kmctl/apm/.apm/skills/decision-log-review/SKILL.md`), and a new
how-to for people, `new:docs/how-to/decide-whether-a-choice-needs-a-decision-record.md`.
A new decision record under `.okf/decisions/` (written with
`kmctl new decision`) records the change and links ADR 0011, whose CLAUDE.md
block told agents to "record each choice as a decision".

Measured effect:

- Expected drop in records: spike:kmctl-decision-bar/1 relabelled the 30
  hidden decisions labelled positive in `.okf/prototypes/decision-gaps/README.md`.
  14 of 30 are kmctl product features, which the "product feature is not a
  decision" clause drops, and 1 more (ADR 0033, itself a lint) is dropped by
  the "no code or lint enforces it" clause; the two sets do not overlap. So
  about half (15 of 30) of the choices that became records in that sample
  would not under the new bar, and 15 of 30 remain.
- Corrections: `grep -c '^## Correction'` finds 97 Correction sections
  across 35 of the 61 numbered records in `.okf/decisions/`. All 10 in ADR
  0012 record detail moving (a file path, a count of install lines, a pinned
  SHA, a docs page moving), none a choice proven wrong; under the new rule
  none of those 10 would have been written. 62 of 63 records were edited
  after their first commit (`git log --follow`).
- The briefing is 456 of its 500-token budget today (`kmctl briefing` in
  this repo), so its change must reword the `decisions/` line, not add one.

The outcome that shows it worked: one test finds the same bar sentence, word
for word, in both `okf-bundle` rule copies, `.claude/rules/okf-bundle.md`,
the CLAUDE.md block `kmctl init` writes and the new how-to, and finds the old
"record each choice as a decision" duty in none of them; the briefing token
budget test still passes.

## Problems

- P1: The rules, the CLAUDE.md block and the briefing tell agents to record each choice as a decision, with no bar, so product features, low-level choices and code-level detail become records
- P2: The rules allow a Correction section of any length for any later change, so records collect essay-length detail corrections (97 across 35 of 61 records), and agents rewrite accepted records to fit a pull request
- P3: The decision-gaps skill and its labelled set count product features and lint-enforced choices as decisions (15 of 30 positives), and decision-log-review does not apply the bar
- P4: People have no docs/ page saying when a choice deserves a decision record
- P5: Nothing tells a reviewer when a pull request rewrites the body of an accepted decision

## Goals

- G1: Agents and people write a decision record only for a choice that changes how the team builds software and that no code or lint enforces, and keep accepted records as written

## Outcomes

### O1: The okf-bundle rule copies state the decision bar
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `packages/kmctl/tests/test_apm_package.py`
- checked by: a test in `packages/kmctl/tests/test_apm_package.py` that finds the bar sentence, including that a product feature or a detail of one is not a decision by itself, in every okf-bundle copy; the OLD_RULES body hash updated with the new ADR named; `scripts/sync_antigravity_rules.py --check`
- seen by: operator

### O2: The rules, the audit prompt and the docs limit a Correction to one dated line per stale fact, send a changed decision to a superseding record, and forbid rewriting an accepted record's text
- kind: behaviour
- goal: G1
- fixes: P2
- needs: none
- touches: `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `packages/kmctl/apm/.apm/skills/decision-log-review/SKILL.md`, `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/tests/test_schema.py`, `action/prompt.md`, `docs/tutorials/audit-your-repository-with-the-agent.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/reference/commands.md`
- checked by: a test in `packages/kmctl/tests/test_apm_package.py` that finds the Correction and no-rewrite sentences in every okf-bundle copy, and a test that `action/prompt.md` and the three docs pages give the same fix for a drifted stable decision (a dated Correction section of one line per stale fact, or a superseding record); `kmctl schema decision` describes the dated Correction section as one line per stale fact (test_schema), and `kmctl decision supersede` still writes its one-line section unchanged (test_supersede passes untouched)
- seen by: operator

### O3: The CLAUDE.md block kmctl init writes and the briefing carry the same bar
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/tests/test_init.py`, `packages/kmctl/tests/test_briefing.py`
- checked by: a test that the init block's duty holds the bar sentence and not "Record each choice as a decision"; `test_briefing_token_budget` and `test_briefing_rules_are_not_in_the_rule_files` pass
- seen by: operator

### O4: The decision-gaps skill and its labelled set apply the bar, remeasured
- kind: behaviour
- goal: G1
- fixes: P3
- needs: O1
- touches: `packages/kmctl/apm/.apm/skills/decision-gaps/references/judging.md`, `packages/kmctl/apm/.apm/skills/decision-gaps/SKILL.md`, `packages/kmctl/apm/.apm/skills/decision-log-review/SKILL.md`, `.okf/prototypes/decision-gaps/README.md`
- checked by: the 15 positives the bar drops (14 product features, ADR 0033) relabelled not a decision in the prototype's labels, its recall and precision measured again by the prototype's scripts, and the skill's evals rerun through skill-creator (`.claude/rules/skills-via-skill-creator.md`) with `packages/kmctl/apm/.apm/skills/decision-gaps/evals/results.md` updated
- seen by: operator

### O5: A how-to for people states the same bar in the same words
- kind: behaviour
- goal: G1
- fixes: P4
- needs: O1
- touches: `new:docs/how-to/decide-whether-a-choice-needs-a-decision-record.md`, `docs/how-to/README.md`
- checked by: the same-sentence test from O1 includes the page; `kmctl check` passes with the regenerated index
- seen by: operator

### O6: `kmctl check --base` warns, without failing, when a change rewrites an accepted decision's text
- kind: behaviour
- goal: G1
- fixes: P5
- needs: none
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/tests/test_check.py`, `packages/kmctl/tests/test_action.py`
- checked by: tests in `packages/kmctl/tests/test_check.py` that `kmctl check --base REF` prints a warning for a changed existing line of a `status: stable` decision and still exits 0, and a test in `packages/kmctl/tests/test_action.py` that the action's checks mode (which passes `--base` on pull requests) shows the warning and passes; the warning names the fix (a one-line dated Correction section, or a superseding record). It stays silent and reports nothing for an appended `## Correction` section, for link rewrites by `kmctl mv`, for the lines `kmctl decision supersede` writes, or for a draft; `kmctl check` never fails on it
- seen by: operator

### O7: A decision record records the new bar and links ADR 0011
- kind: support
- goal: G1
- fixes: P1
- needs: O1, O2, O3, O6
- touches: `new:.okf/decisions/0071-a-decision-record-is-for-a-choice-that-changes-how-the-team-builds.md`, `.okf/decisions/index.md`, `.okf/summary.md`
- checked by: `kmctl check` and strict OKF validation pass; the record names the rejected alternative (keep recording each choice). Its number is the next free one when it is built (0071, after the siblings took 0066 to 0070)
- seen by: operator

## Could invalidate this plan

- The decision-gaps skill was measured on 30 labelled hidden decisions (`.okf/prototypes/decision-gaps/README.md`). If many of those labels are choices code or a lint already enforces, the new bar contradicts the labelled set. Settled by spike:kmctl-decision-bar/1: the enforcement clause relabels 1 of 30; its warning that 14 of 30 are product features is now a requirement (the bar sentence excludes product features, and O4 relabels and remeasures them).
