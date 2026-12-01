---
type: prototype
title: "Decision quality"
description: "How good kmctl's decision records are against an operator-labelled gold set of 30 real changes: bar precision and recall, Decision match, length, shape, readability and cost, for a baseline arm on today's rules and an after arm once kmctl-structure-only lands; the baseline arm has run against the operator's labels (bar precision 0.58, recall 0.96, 73% of bodies over 200 words); the after arm on the new rules: no body over 200 words, but recall 0.53 and shape compliance 0.29; and arm after2, with the instructions leading with writing the draft unasked: recall 0.64, within noise of the after arm."
tags: [prototype, decisions]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T13:49:07Z
---

# Decision quality

## Question

Users say kmctl's decision records are too many, too long and read as if
Claude wrote them, so people skip them. The proposal
[kmctl-structure-only](../../proposals/kmctl-structure-only.md) answers with
a stricter bar for when to write a record and a short shape with length
caps. Does it make the records better? This prototype turns that into
numbers: a gold set the operator labels, a runner that has a model write
records for 30 real changes under one ref's kmctl rules (an arm), and a
score against the gold. The baseline arm runs on today's rules; the after
arm runs the same way once the proposal's tickets land.

## Method

The 30 changes come from [Decision gaps](../decision-gaps/README.md), which
split this repository's history into merge units and hid each unit's
decision records from a reader.

1. `scripts/select_units.py` picks 30 units by fixed category and writes
   `results/sample.json`: 10 hidden positives that stay decisions under the
   new bar (process, architecture, toolchain), 8 hidden positives that are
   kmctl product behaviour (the bar's "not a decision by itself" case), 4
   units decision-gaps labelled a gap, 4 it labelled a false alarm, and 4
   plain negatives (2 fixes, 2 docs changes). Which positive is which comes
   from spike:kmctl-decision-bar/1; ADR 0033 (itself a lint), the unit that
   added ADRs 0036 to 0041 (both kinds) and ADR 0030 (no code) are left out.
   The units of ADRs 0014, 0023, 0042 and 0043 are always in, because
   spike:kmctl-short-decisions/1 rewrote those records; each category's
   other slots are spread evenly over its candidates in history order, so a
   rerun writes the same file. The category only helps pick a balanced set:
   the gold comes from the operator, and decision-gaps' labels were written
   by Claude.
2. `scripts/drafts.py` writes a draft Decision sentence ("We chose X over Y
   because Z") for each unit with something to draft from, into
   `results/drafts.json`: the spike's rewrite where one covers the unit
   (`results/rewrites/`, copied from spike:kmctl-short-decisions/1), else
   the hidden ADR's title, description and Decision section, else the
   decision-gaps judge's choice and rejected option, the last two
   compressed by one Sonnet `claude -p` call each. Plain negatives get none.
3. `scripts/label.py --login LOGIN` serves one local page (standard library
   `http.server`, on 127.0.0.1). It shows the bar sentence, then per change
   its real subject, and its message, plan intent and files as
   decision-gaps' `hide.py` shows them, and asks: (1) does it need a record, and (2) for
   each yes, accept or edit the draft. (3) It asks for a 1 to 5 rating, "can
   a teammate get it in 30 seconds", of 20 records: the 10 the spike
   rewrote, as they are now and as rewritten, in a fixed mixed order. (4)
   After the baseline run it shows up to 20 written records next to the
   operator's sentence and asks whether each matches on choice, rejected
   option and reason. In this run 8 of the 20 items were on changes labelled
   "no record", so they had no gold sentence to show. The subject is shown unstripped on purpose: the person
   labels the truth, and a stripped subject is blank when it names the
   decision (changes 7, 11, 19 and 23). Every answer goes to `results/gold.json` at once, with
   `by: human:LOGIN`, so a stop resumes. gold.json stores the bar sentence
   the page showed, word for word as kmctl-decision-bar's eval pins it:
   "A decision record is written only when a choice changes how the team
   builds software (process, architecture, conventions, the toolchain) and
   no code or lint already enforces it. A product feature, or a detail of
   one, is not a decision by itself."
4. `scripts/run_arm.py ARM REF` checks REF out in a temporary worktree and
   builds the writer's context from it: the Claude copy of the okf-bundle
   rule, the CLAUDE.md block and briefing from that ref's `kmctl init` and
   `kmctl briefing`, and a decision written by the library function
   `new_concept` with a fixed time (never `kmctl new`, which kmctl-thin-cli
   removes). Timestamps and kmctl's version are replaced with fixed values,
   so a rebuild from one ref gives the same bytes; the context is frozen in
   `results/ARM/context.md.txt`. For each change it asks the writer (decision-gaps'
   judge call: Sonnet, an empty folder, no tools, MCP or settings) three
   times for the records the change needs, with the same hidden input the
   judge saw. It adds each record to a scratch repository set up by that
   ref's `kmctl init`, through `new_concept` and then the record's body, and
   runs that ref's `kmctl check`. When the check reports findings on the
   records' own files, the writer gets one more call with them, as an agent
   would from the pre-commit hook; the revised answer is scored and the
   first kept beside it. Each sample is a line of
   `results/ARM/records.jsonl` with its cost.
5. `scripts/match.py ARM` asks the same judge, per written record, whether
   its Decision matches the operator's sentence on choice, rejected option
   and reason, and for a 1 to 5 readability rating; it also rates the 20
   records the operator rated, once, into `results/calibration.jsonl`.
6. `scripts/score.py` prints, per arm, and writes to
   `results/ARM/scores.json`: bar precision and recall against the
   operator's (1) with 95% Wilson intervals; the Decision match rate; body
   and description words against the caps 200/400 and 25/40, counted as
   kmctl-short-decisions counts them; shape compliance (the spike's shape
   check, copied in); readability (median Flesch reading ease and median
   model rating); records per change; and the arm's model cost. It prints
   the judge's agreement with the (4) labels, over every arm's labels since
   every arm uses the same judge (in this run the operator delegated (4) to
   claude-opus/5.5, so it measures Sonnet's judge against Opus, not against
   the operator), and each readability
   candidate's Spearman rho with (3), and marks a metric unvalidated when
   its check misses the bar: judge agreement 85%, rho 0.6. It warns when an
   arm's frozen rule lacks the bar sentence gold.json stores, so a later
   rewording shows instead of slipping by. Today's rule predates the bar,
   so it always warns on the baseline.

7. `scripts/label_stats.py` prints the counts this README gives about the
   drafts, the (4) items and the labels that go against the bar, from
   `sample.json`, `gold.json`, `drafts.json` and the (4) items.
8. `scripts/recall_split.py` prints each arm's bar recall, counted as
   `score.py` counts it, on the "yes" changes the bar plainly covers and on
   the product-feature ones, split as `label_stats.py` splits them.

`scripts/common.py` holds what the scripts share: the bar sentence, the
model call and the hidden change text, which imports decision-gaps'
`hide.py`. `tests/test_decision_quality_prototype.py` checks each script
without a model: the sample's counts and rerun, the drafts, the page's
saved answers, the runner on temporary git refs (one with a real kmctl, one
with a fake whose check caps record length), the scoring on fixture results,
the recall split, and that this README holds every number in each
`scores.json`.

```
python3 .okf/prototypes/decision-quality/scripts/select_units.py
python3 .okf/prototypes/decision-quality/scripts/drafts.py
python3 .okf/prototypes/decision-quality/scripts/label.py --login LOGIN
python3 .okf/prototypes/decision-quality/scripts/run_arm.py baseline HEAD && python3 .okf/prototypes/decision-quality/scripts/match.py baseline && python3 .okf/prototypes/decision-quality/scripts/score.py baseline
python3 .okf/prototypes/decision-quality/scripts/label_stats.py
python3 .okf/prototypes/decision-quality/scripts/recall_split.py
```

The baseline runs at the commit before kmctl-decision-bar and
kmctl-short-decisions land; `results/baseline/arm.json` records which.

### The after arm

The ticket kmctl-decision-quality-after re-runs the same measurement once
both have landed:

```
python3 .okf/prototypes/decision-quality/scripts/run_arm.py after HEAD && python3 .okf/prototypes/decision-quality/scripts/match.py after && python3 .okf/prototypes/decision-quality/scripts/score.py
```

Run at the baseline's commit, it rebuilds the baseline's `context.md.txt`
byte for byte.

## Results

### The sample

`select_units.py` picked 10 hidden positives that stay decisions, 8 hidden
positives that are product features, 4 gaps, 4 false alarms and 4 plain
negatives:

| Category | Unit | ADR | Change | Draft from |
|---|---|---|---|---|
| decision | `ab222151` | 0010 | audit-any-provider | adr |
| decision | `5e44bcdc` | 0013 | apm-distribution | adr |
| decision | `0738228c` | 0014 | apm-only-install | rewrite |
| decision | `20b8a780` | 0017 | standalone-agent | adr |
| decision | `323f2933` | 0022 | docs-frontmatter-indexes | adr |
| decision | `d38c9bf2` | 0025 | starter-in-repo | adr |
| decision | `24e14f85` | 0031 | decision-draft-status | adr |
| decision | `76d22599` | 0035 | hermes-workflows | adr |
| decision | `56587c0d` | 0043 | kmaudit-package | rewrite |
| decision | `41a113b3` | 0045 | apm-per-package | adr |
| feature | `83c28299` | 0011 | init-seeds-the-habit | adr |
| feature | `1c668bcf` | 0016 | antigravity-rules | adr |
| feature | `5a2124ba` | 0019 | plugin-remove | adr |
| feature | `b904fa79` | 0023 | verify-verb | rewrite |
| feature | `006ac850` | 0026 | kmctl-follows-the-pin | adr |
| feature | `30a78c56` | 0029 | drop-summary-nudge | adr |
| feature | `d868a87c` | 0034 | pull request 41, mv-verb | adr |
| feature | `36d0e273` | 0042 | audit: code view, code coverage | rewrite |
| gap | `3b1acae3` | | scaffold-init | judge |
| gap | `f83d4ed6` | | schema-verbs | judge |
| gap | `b49e8332` | | ci-toiminnot | judge |
| gap | `c92c6e0d` | | ci-per-package | judge |
| false alarm | `8f70b4b8` | | plugin-install-verb | judge |
| false alarm | `bb2a4b6a` | | kmctl-doctor | judge |
| false alarm | `811bd478` | | pre-commit hook for the Antigravity rules | judge |
| false alarm | `642d7236` | | doctor-correct-setups | judge |
| plain | `72684f1b` | | review-hardening (fixes) | none |
| plain | `9ec98cc3` | | consumer-surfaces (fixes) | none |
| plain | `f6aa549f` | | docs: trusting the folder for Antigravity | none |
| plain | `876344b0` | | docs: the summary nudge hook | none |

`drafts.py` wrote 26 drafts: 4 from the spike's rewrites, 14 from the
hidden ADRs and 8 from judge claims. The 22 Sonnet calls cost $0.27 in all.

### Baseline arm

Today's rules (the baseline ref), 3 samples for each of the 30 changes, 90
samples in all, 0 unparsed, 0 revise calls. Run on 2026-11-30.

| Metric | Baseline |
|---|---|
| Bar precision, 95% interval* | 0.58 [0.47, 0.69] |
| Bar recall, 95% interval* | 0.96 [0.85, 0.99] |
| Records written | 109 |
| Records per change | 1.21 |
| Body words, median | 281 |
| Bodies over 200 words / over 400 | 0.73 / 0.07 |
| Description words, median | 28 |
| Descriptions over 25 words / over 40 | 0.62 / 0.0 |
| Shape compliance | 0.0 |
| Decision match rate (unvalidated) | 0.17 |
| Judge agreement with the delegated (4) labels (36 answers) | 0.72 |
| Readability, model rating median (rho 0.67 with the operator's 20 ratings) | 4 |
| Flesch reading ease median (rho -0.18: dropped) | 61.6 |
| Ratings used to validate readability | 20 |
| Cost of the run (writer and judge) | $6.46 |

\* The Wilson intervals treat the 90 samples as independent. They are not:
they are 3 samples on each of 30 changes, and samples on one change tend to
agree, so the true intervals are wider than shown.

Read: today's rules make the writer record almost every change (recall
0.96) but 42% of what it writes is a record the operator said is not needed
(precision 0.58). Three in four bodies run past 200 words. That is the "too
many, too long" complaint in numbers.

**What is validated.** Bar precision and recall rest on the operator's own
labels. Length, shape and volume are counted. The model's readability rating
tracks the operator's (rho 0.67, over the 0.6 bar); Flesch runs against it
(rho -0.18) and is dropped. The Decision match rate is **not** validated: the
Sonnet judge agreed with the (4) labels on 72% of 36 answers, under the 85%
bar, so it is reported but not used to compare arms. Those labels were
delegated to claude-opus/5.5 (see below), so this measures Sonnet's judge
against Opus, not against the operator. It covers 36 answers, not the 60 the
plan's bar names: `match.py` asks the judge no field questions on a change
with no gold sentence, so the 24 delegated "no" answers on the 8 no-record
items are never compared. `score.py` counts every arm's (4)
labels, because both arms use the same judge, so the after arm is checked
against the same labels.

**Who labelled what.** (1) record or not, (2) the Decision sentences and (3)
the 20 ratings are the operator's (`by: human:jasper`). (4), the 60 match
answers, was delegated: the operator asked Claude to finish it, and those
answers carry `by: delegated:claude-opus/5.5 for human:jasper`. For the 8
match items on changes the operator labelled "no record", all three answers
are no: the record should not exist, so it cannot match. For the 12 with a
gold sentence, the judgement read each record in full.

**What the operator noted while labelling and reading the records.** The written records name the
same choice as the gold almost every time, but often a different rejected
option, and seldom the gold's reason. The long records list rejected options
without saying why. The operator's note: a short record may run a little
longer to say briefly why each other option was rejected, or why a previous
decision was superseded.

**Inconsistencies in the labels, flagged for the operator** (not changed):

1. 5 product-feature changes are labelled "needs a record" (11, 12, 14,
   15 and 16), while the bar says a product feature is not a decision by
   itself. 14 (`verify` verb) is yes and 17 (`mv` verb) is no, the same kind
   of change.
2. 24 (`kmctl doctor`) is yes, 23 (`plugin install`) is no.
3. Pairs on one subject differ: 1 no and 4 yes (the CI audit's runtime);
   2 no and 3, 10 yes (APM packaging); 6 no and 10 yes (repository layout);
   21 no and 22 yes (CI toolchain).

Either the bar should say which product choices count (for example a new
user-facing command), or those labels should change. Until one of them does,
bar precision and recall measure against labels that go against the bar's
product-feature clause in 6 of 30 changes (11, 12, 14, 15, 16 and 24), and
the 4 pairs in item 3 (8 more changes: 1, 2, 3, 4, 6, 10, 21 and 22)
disagree with each other.

The baseline ref's rule does not hold the bar sentence, so `score.py` warns
on every baseline run; that is expected.

### After arm

The rules at main after kmctl-structure-only's code tickets landed (the
decision bar, the short shape and its caps, the MCP server and the thin
CLI), the same 30 changes, 3 samples each, 90 samples in all, 0 unparsed,
1 revise call. Same writer, judge and gold as the baseline. Run on
2026-12-01; `results/after/arm.json` records the commit. This measures the
epic's whole writing context at that ref, not the bar and the shape alone.

| Metric | Baseline | After |
|---|---|---|
| Bar precision, 95% interval* | 0.58 [0.47, 0.69] | 0.62 [0.46, 0.75] |
| Bar recall, 95% interval* | 0.96 [0.85, 0.99] | 0.53 [0.39, 0.67] |
| Records written | 109 | 41 |
| Records per change | 1.21 | 0.46 |
| Body words, median | 281 | 156 |
| Bodies over 200 words / over 400 | 0.73 / 0.07 | 0.0 / 0.0 |
| Description words, median | 28 | 19 |
| Descriptions over 25 words / over 40 | 0.62 / 0.0 | 0.0 / 0.0 |
| Shape compliance | 0.0 | 0.29 |
| Decision match rate (unvalidated) | 0.17 | 0.35 |
| Judge agreement with the delegated (4) labels (36 answers) | 0.72 | 0.72 |
| Readability, model rating median (rho 0.67 with the operator's 20 ratings) | 4 | 4 |
| Flesch reading ease median (rho -0.18: dropped) | 61.6 | 58.3 |
| Ratings used to validate readability | 20 | 20 |
| Cost of the run (writer and judge) | $6.46 | $5.42 |

\* As above, the intervals are too narrow: 3 samples on each of 30 changes
are not independent.

Read:

- **Length is fixed.** No body is over 200 words (was 73%), the median body
  fell from 281 to 156 words, and no description is over 25 words (was
  62%).
- **Fewer records, but recall fell.** The writer wrote 41 records, not 109.
  Precision barely moved (0.58 to 0.62; the intervals overlap), and recall
  fell from 0.96 to 0.53: the writer now skips about half the changes the
  operator labelled "needs a record". The cause is not known. It is not the
  label conflict above: `scripts/recall_split.py` shows recall fell about
  as far on the 9 "yes" changes the bar plainly covers as on the 6
  product-feature ones. Follow-up `decision-recall-under-the-bar` makes the
  instructions lead with writing the draft unasked, ahead of the bar, and
  `decision-quality-after2` measures the effect.
- **The shape is mostly not followed.** 29% of records follow the short
  shape, up from none. The caps are code (`kmctl check`); the shape is
  still prose. Follow-up `decision-shape-compliance` measures which part
  breaks and whether the check should enforce it.
- **Readability is unchanged.** The model's rating, validated against the
  operator's (rho 0.67), held at a median of 4.
- **Not used to compare.** The Decision match rate rose from 0.17 to 0.35,
  but its judge is still unvalidated (agreement 0.72, under 0.85).

### After2 arm

The same as the after arm, at main after `decision-recall-under-the-bar`
landed (commit in `results/after2/arm.json`): the CLAUDE.md block's duty 1
and the rule's Decisions section now lead with "When a choice meets this
bar, write its draft record in the same change, without being asked:",
then the unchanged bar sentence. `results/after2/context.md.txt` holds that
sentence and differs from the after arm's. 90 samples, 0 unparsed, 0
revise calls; run on 2026-12-01.

| Metric | Baseline | After | After2 |
|---|---|---|---|
| Bar precision, 95% interval* | 0.58 [0.47, 0.69] | 0.62 [0.46, 0.75] | 0.69 [0.54, 0.81] |
| Bar recall, 95% interval* | 0.96 [0.85, 0.99] | 0.53 [0.39, 0.67] | 0.64 [0.5, 0.77] |
| Records written | 109 | 41 | 42 |
| Records per change | 1.21 | 0.46 | 0.47 |
| Body words, median | 281 | 156 | 159.5 |
| Bodies over 200 words / over 400 | 0.73 / 0.07 | 0.0 / 0.0 | 0.0 / 0.0 |
| Description words, median | 28 | 19 | 19.0 |
| Descriptions over 25 words / over 40 | 0.62 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Shape compliance | 0.0 | 0.29 | 0.55 |
| Decision match rate (unvalidated) | 0.17 | 0.35 | 0.28 |
| Judge agreement with the delegated (4) labels (36 answers) | 0.72 | 0.72 | 0.72 |
| Readability, model rating median (rho 0.67 with the operator's 20 ratings) | 4 | 4 | 4.0 |
| Flesch reading ease median (rho -0.18: dropped) | 61.6 | 58.3 | 59.3 |
| Ratings used to validate readability | 20 | 20 | 20 |
| Cost of the run (writer and judge) | $6.46 | $5.42 | $5.39 |

\* As above, the intervals are too narrow.

`scripts/recall_split.py` on the three arms:

| Gold "yes" changes | Baseline | After | After2 |
|---|---|---|---|
| The 9 the bar plainly covers | 25/27 = 0.93 | 14/27 = 0.52 | 17/27 = 0.63 |
| The 6 product features | 18/18 = 1.0 | 10/18 = 0.56 | 12/18 = 0.67 |

Read:

- **Leading with the instruction is not enough.** Recall rose from 0.53 to
  0.64, short of the 0.85 the follow-up aimed for and far below the
  baseline's 0.96. Its interval [0.5, 0.77] overlaps the after arm's
  [0.39, 0.67], so even the rise may be noise. On the 9 changes the bar
  plainly covers, the writer still skips 10 of 27 samples (0.63, against
  the baseline's 0.93). What is left untested, for the operator to choose
  from: the bar's own scope (ADR 0071, still a draft), and how the writer
  reads "no code or lint already enforces it", which can exclude a choice
  that some file in the change merely reflects.
- **Precision and shape moved up, within noise for precision.** Precision
  went from 0.62 to 0.69, but the intervals overlap widely ([0.46, 0.75]
  and [0.54, 0.81]), so the gain is not shown. Shape compliance went from
  0.29 to 0.55; it has no interval, and 3 samples on 30 changes make it
  noisy too. The writer wrote about as many records as before (42, against
  41).
- **Length stays fixed.** No body over 200 words; median 159.5.
- **Not used to compare.** The Decision match rate (0.28) still rests on an
  unvalidated judge.

## Conclusion

The baseline showed the complaint is real: too many records (precision
0.58) and too long (73% over 200 words). After the epic, records are short
(none over 200 words) and fewer (41, not 109), but the bar now misses half
the operator's "needs a record" changes (recall 0.53), and most records do
not follow the short shape (0.29). With the instructions leading with
writing the draft unasked (`decision-recall-under-the-bar`, arm after2),
recall was 0.64 and shape compliance 0.55: not enough to close the gap,
and within noise of the after arm for recall. Two levers are left, both
the operator's to choose: the bar's own scope (ADR 0071, still a draft),
and how the writer reads "no code or lint already enforces it".
`decision-shape-compliance` still takes on the shape.

Limits known now: the writer sees file lists and the plan's intent, not
diffs, as decision-gaps' judge did. The scratch repository holds none of
the files a record links to, so the runner drops `kmctl check`'s link
findings instead of asking the writer to fix links that are good in the
real repository. The ratings set (3) holds records about this repository
only, written by agents under older rules.
