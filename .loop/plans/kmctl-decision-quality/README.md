---
type: plan
title: 'Plan: kmctl-decision-quality'
description: Measure decision-record quality against an operator gold set on 30 real changes, today's kmctl rules as the baseline arm, with one command to re-run the after arm when the epic lands.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:13:52+00:00'
slug: kmctl-decision-quality
epic: kmctl-structure-only
depends_on: []
priority: null
schema_version: '2.0'
---

# kmctl-decision-quality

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

Users say kmctl's decision records are too many, too long and read as
written by Claude, so people skip them. The epic `kmctl-structure-only`
answers with a stricter bar for when to write one (`kmctl-decision-bar`) and
a short shape with length caps (`kmctl-short-decisions`). This ticket turns
the epic's effect on records into numbers: a gold set labelled by the
operator, a script that has a model write records for 30 real changes under
one arm's kmctl rules, and a score against the gold. It runs the baseline arm
on today's rules, before those two tickets change them, and gives one command
anyone can re-run for the after arm.

**Measured** (the population this samples). `.okf/prototypes/decision-gaps/`
split this repository's history into 161 merge units; 30 hidden positives
added a decision record (ADRs 0010 to 0045), and its judge raised 32 claims
on the other units, labelled 10 gap, 7 false alarm (features and interface
details) and 15 recorded in the unit. Those labels were written by Claude
(`.okf/prototypes/decision-gaps/results/labels.json`), not a person, so they
are not gold. spike:kmctl-decision-bar/1 found 14 of the 30 positives are
kmctl product behaviour and 1 (ADR 0033) is itself a lint, so the new bar
drops about 15 of 30. spike:kmctl-short-decisions/1 rewrote 10 records
(ADRs 0005, 0007, 0009, 0014, 0023, 0042, 0043, 0051, 0057, 0059) into the
short shape; 4 of them (0014, 0023, 0042, 0043) are decision-gaps units. Over
the 65 records in `.okf/decisions/`, body length runs median 516 words, 49
over 400 (the short-decisions plan's count). One decision-gaps judge call
cost $0.018 median ($3.19 for 161 units, Sonnet through `claude -p`).

**What it builds**, in a new prototype `.okf/prototypes/decision-quality/`
(per `.claude/rules/docs-layout.md`: every number in its README comes from a
script in the folder):

1. **The 30 changes.** `new:.okf/prototypes/decision-quality/scripts/select_units.py` picks them from decision-gaps'
   `units.jsonl` by fixed category and writes `new:.okf/prototypes/decision-quality/results/sample.json`: 10
   hidden positives that stay decisions under the new bar (process,
   architecture, toolchain), 8 hidden positives that are product features
   (the bar's "not a decision by itself" case), 4 labelled gaps, 4 labelled
   false alarms, and 4 plain negatives (fixes, docs). Units 0014, 0023, 0042
   and 0043 are in. The category is a selection aid only; gold comes from
   the operator.
2. **Drafts to correct.** For each change, a draft Decision sentence ("We
   chose X over Y because Z"): from the spike's rewrite where one covers the
   unit, else from the hidden ADR's Decision section or the decision-gaps
   judge's `choice` and `rejected`, compressed by one model call. Written to
   `new:.okf/prototypes/decision-quality/results/drafts.json`.
3. **Labelling page.** `new:.okf/prototypes/decision-quality/scripts/label.py` starts a local server (standard
   library `http.server`, no new dependency) with one page that shows, per
   change: its subject, stripped intent and files (as decision-gaps' `hide.py`
   shows them), the new bar's sentence, and the draft. The bar sentence is
   fixed here, word for word, so the gold and the after arm judge the same
   bar (review finding p2, plan round 1): "A decision record is written only when a choice changes how the team builds software (process, architecture, conventions, the toolchain) and no code or lint already enforces it. A product feature, or a detail of one, is not a decision by itself."
   `gold.json` stores the exact text shown, and `score.py` prints a warning
   when the after ref's okf-bundle rule does not contain it, so a later
   rewording is visible instead of silent. The operator answers (1) record or not, (2) for each yes, accepts or
   edits the draft, and (3) rates about 20 records 1 to 5 on "can a teammate
   get it in 30 seconds": the 10 originals and their 10 rewrites from
   spike:kmctl-short-decisions/1. A second short screen, after the baseline
   run, asks (4) for about 20 written records whether each matches the gold
   on choice, rejected option and reason, to validate the judge. Every answer
   is saved at once to `new:.okf/prototypes/decision-quality/results/gold.json` with `by: human:<login>`, so a stop
   resumes. Budget: about 35 minutes for (1) to (3) and 10 for (4).
4. **The arm runner.** `scripts/run_arm.py ARM REF` builds the writer's
   context from kmctl at git ref REF (a temporary worktree): the Claude copy
   of the `okf-bundle` rule, the CLAUDE.md block `kmctl init` writes, the
   briefing, and a decision written by kmctl's template. It gets each piece
   through what every ref keeps, so `kmctl-thin-cli` cannot break it (review
   finding p1): the rule file read from the worktree; the block and the
   briefing from `kmctl init` and `kmctl briefing`, which the thin CLI keeps;
   and the template from the library function `new_concept` called with a
   fixed `now`, not the `kmctl new` verb thin-cli removes. Fields that change
   per run (`generated.at`, the version in `generated.by`) are normalised to
   fixed values, so a rebuild from the same ref gives the same bytes. It writes that
   context to results/ARM/context.md.txt (the frozen copy of the arm's rules;
   the baseline's is committed), then, for each change, asks the model what
   records the change needs given that context, three samples per change,
   with the same `claude -p` call decision-gaps' `judge.py` makes (Sonnet, an
   empty folder, no tools, no MCP, no settings), and the same hidden input.
   Each answer (zero or more records) and its `total_cost_usd` go to
   results/ARM/records.jsonl; a stopped run resumes. **One revise turn**
   (review finding p3): an agent in a session commits through the
   `kmctl check` pre-commit hook, so after the first answer the runner writes
   the records into a scratch repository set up by that ref's `kmctl init`,
   runs that ref's `kmctl check`, and when it reports findings on the records
   gives the writer one more call with the findings. The revised answer is
   the one scored; the first is kept beside it. The runner adds each record
   the way a session does, through that ref's library function `new_concept`
   (which writes the index entry) and then the record's body, so the check
   never reports bookkeeping the writer cannot fix; only findings on the
   record's own content are passed back, and a record with none gets no
   revise call (review finding p5, plan round 2). On the baseline ref the
   check has no length rule, so few or no revise calls happen there; on the
   after ref it is how the caps reach the records, as in a real session. Skills are not in the
   context: none is used when an agent writes a record during a change.
5. **Scoring.** `scripts/match.py ARM` asks a judge (same call) whether each
   written record's Decision matches the gold sentence on choice, rejected
   option and reason. `new:.okf/prototypes/decision-quality/scripts/score.py` prints, per arm: bar precision and
   recall against gold (1) with Wilson intervals; the share of records whose
   Decision matches gold on all three; body and description words against
   the caps 200/400 and 25/40 (counted as `kmctl-short-decisions` counts
   them: outside front matter, before the first `## Correction`, without HTML
   comments); shape compliance (the spike's shape check, copied in); a
   readability score; records per change; and cost per run. It also prints
   the judge's agreement with the operator's (4) and the Spearman correlation
   of each readability candidate (a stdlib Flesch reading ease, and a model
   1 to 5 rating) with the operator's (3). A metric is reported only if it
   passes: judge agreement at least 85% of the 60 field answers, readability
   rho at least 0.6 over the 20 ratings; otherwise score.py prints it as
   unvalidated and the README says so. score.py also writes the same numbers
   to results/ARM/scores.json, which the README test reads.

**The after arm.** Re-measuring is part of the epic's definition of done.
The ticket `kmctl-decision-quality-after` re-runs it once `kmctl-decision-bar`
and `kmctl-short-decisions` have both landed, so neither sibling's plan
review reopens. The command is

`python3 .okf/prototypes/decision-quality/scripts/run_arm.py after HEAD && python3 .okf/prototypes/decision-quality/scripts/match.py after && python3 .okf/prototypes/decision-quality/scripts/score.py`

and the README gives it. This plan cannot hold an outcome that waits for the
other tickets: they depend on this one, so `depends_on` would make a cycle.

**Depends on the operator.** Gold labels (1) to (4) are the operator's step,
about 45 minutes in two sittings. The ticket cannot finish without them; the
builder starts the page and hands over, and runs the baseline and scoring
once (1) to (3) are saved.

**Expected cost of one arm**: 90 writer calls at about $0.04 (decision-gaps'
$0.018 plus about 4,000 words of rules in, a record out) and up to 90 judge
calls at about $0.02, plus at most one revise call per sample that has content findings, so about $5 to $12 per arm and about 30 minutes;
spike question 1 measures the per-call figure.

**Outcome that shows it worked:** the prototype README reports the baseline
arm's bar precision and recall against the operator's gold, the Decision
match rate with judge agreement, the word, shape, readability and volume
numbers, and cost; `score.py` prints exactly those numbers from the committed
results (a test checks the README against it); and running the after-arm
command on the baseline ref reproduces the baseline's frozen context
byte for byte.

## Problems

- P1: Nothing measures how good kmctl's decision records are, so the epic's effect on the "too many, too long, Claude-ish" complaint can only be judged by impression
- P2: No person-labelled set exists for this history: decision-gaps' labels are Claude-written under the old bar, and nothing gives a gold Decision sentence or a readability rating for a record
- P3: Today's rules are about to change in `kmctl-decision-bar` and `kmctl-short-decisions`, and no frozen copy of them or re-runnable arm exists to compare against

## Goals

- G1: The epic's effect on decision records is a set of numbers (bar precision and recall, Decision match, length, shape, readability, volume, cost) against operator gold, for a baseline and an after arm run the same way

## Outcomes

### O1: Thirty balanced changes are picked and seeded with draft Decision sentences
- kind: support
- goal: G1
- fixes: P2
- needs: none
- touches: `new:.okf/prototypes/decision-quality/scripts/select_units.py`, `new:.okf/prototypes/decision-quality/scripts/drafts.py`, `new:tests/test_decision_quality_prototype.py`, `new:.okf/prototypes/decision-quality/results/sample.json`, `new:.okf/prototypes/decision-quality/results/drafts.json`
- checked by: `new:.okf/prototypes/decision-quality/results/sample.json` holds 30 units in the stated category counts, including the units of ADRs 0014, 0023, 0042 and 0043; `new:.okf/prototypes/decision-quality/results/drafts.json` has one draft per unit that has something to draft from (a hidden ADR, a spike rewrite or a judge claim), taken from the spike rewrite where one exists, and none for the 4 plain negatives; rerunning `select_units.py` gives the same file
- seen by: operator

### O2: A local labelling page writes the operator's gold labels to the prototype
- kind: support
- goal: G1
- fixes: P2
- needs: O1
- touches: `new:.okf/prototypes/decision-quality/scripts/label.py`, `tests/test_decision_quality_prototype.py`, `new:.okf/prototypes/decision-quality/results/gold.json`
- checked by: a test in `new:tests/test_decision_quality_prototype.py` posts an answer of each kind to the server on a temporary copy and finds it saved in `gold.json`; the operator's real labels for (1) to (3), then (4), are in `new:.okf/prototypes/decision-quality/results/gold.json` marked `human:`
- seen by: operator

### O3: An arm runner freezes one kmctl ref's rules and writes records for every change
- kind: support
- goal: G1
- fixes: P3
- needs: O1
- touches: `new:.okf/prototypes/decision-quality/scripts/run_arm.py`, `tests/test_decision_quality_prototype.py`, `new:.okf/prototypes/decision-quality/results/baseline/context.md.txt`, `new:.okf/prototypes/decision-quality/results/baseline/records.jsonl`
- checked by: `new:.okf/prototypes/decision-quality/results/baseline/context.md.txt` holds the baseline ref's rule, block, briefing and template, and rebuilding it from the same ref gives the same bytes (test); `new:.okf/prototypes/decision-quality/results/baseline/records.jsonl` holds 3 samples for each of 30 units with a cost each, each with its first answer, the ref's `kmctl check` findings and the revised answer (test on a fixture ref: a record over a cap gets one revise call carrying the finding)
- seen by: operator

### O4: Records are scored against gold with a judge and a readability metric validated on the operator's labels
- kind: support
- goal: G1
- fixes: P1
- needs: O2, O3
- touches: `new:.okf/prototypes/decision-quality/scripts/match.py`, `new:.okf/prototypes/decision-quality/scripts/score.py`, `new:.okf/prototypes/decision-quality/results/baseline/matches.jsonl`, `new:.okf/prototypes/decision-quality/results/baseline/scores.json`
- checked by: score.py prints judge agreement with the operator's (4) and the Spearman rho of each readability candidate with (3), and marks a metric unvalidated when it misses its bar (85%, 0.6)
- seen by: operator

### O5: The prototype README reports the baseline arm and the command that re-runs the after arm
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O2, O3, O4
- touches: `new:.okf/prototypes/decision-quality/README.md`, `.okf/prototypes/index.md`
- checked by: `tests/test_decision_quality_prototype.py` finds, for every results/ARM/scores.json that exists (the baseline now, the after arm once `kmctl-decision-quality-after` runs it), each of its numbers in the README; the README holds the after-arm command; `kmctl check` and strict OKF validation pass
- seen by: operator

## Could invalidate this plan

- The arm runner asks a model with no tools, given the arm's rules as text, what records a change needs. If that does not behave like an agent writing records in a session (no parseable answer, or records nothing like the ones agents wrote under the same rules), the numbers measure the prompt, not kmctl, and O3 needs another approach. Settled by spike:kmctl-decision-quality/1: all 7 calls (5 hidden positives, 2 negatives) returned a parseable list; the writer wrote records on all 5 positives and none on the negatives, with titles matching the hidden ADRs' choices (one positive got 3 records for the real 1); median body 262 words against 461 for the real ADRs (0.57x); $0.053 and 9.4 s per call. Limits: 7 units; the writer sees file lists and plan intent, not diffs, as judge.py does.
