---
type: plan
title: 'Plan: kmctl-short-decisions'
description: New decision records take a short fixed shape in plain language, and kmctl check caps the body and description of the records a change adds.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T12:53:57+00:00'
slug: kmctl-short-decisions
epic: kmctl-structure-only
depends_on:
- kmctl-decision-quality
- kmctl-decision-bar
- kmctl-accept-by-suggestion
priority: null
schema_version: '2.0'
---

# kmctl-short-decisions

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

User feedback from a team using kmctl: there are too many decision
records, and each is long and hard to read, so nobody really reads them.
`kmctl-decision-bar` owns WHEN a record is written; this ticket owns HOW it
reads. Decided by the operator: a short fixed shape, a short plain-language
rule for records, and length caps that `kmctl check` enforces.

**Measured** (prototype .okf/prototypes/decision-length/, script measure.py
and its output results.tsv; not yet tracked by git, so not backticked here).
Over this repository's 65 records, first committed 2026-10-15 to
2026-11-29 (9.8 a week), counting words outside the front matter as
`body_words` in `packages/kmctl/src/kmctl/summary.py` does:

- Body: median 516 words, max 2,267; 64 over 200, 49 over 400, 15 over 800.
- Body without `## Correction` sections: median 474, max 1,282; 57 over
  200, 43 over 400, 8 over 800. Corrections hold 10,407 of the 29,772 words
  in the 38 records that have one (35%).
- `description`: median 31 words, max 75; 50 over 25, 8 over 40.
- 62 of 65 records were edited after their first commit; 43 of those are
  over 400 words without Corrections.

(Counting the whole file, front matter included, gives median 590 and max
2,355, which is why the first count in the request (553 and 2,492) differs.)

The caps stand as given. The full shape (a sentence title, three context
sentences, one decision sentence, three bullets) runs to about 200 words, so
200 is its natural size and 400 leaves room. spike:kmctl-short-decisions/1
rewrote 10 real records into the shape: all 10 fit 400 words (max 234; ADR
0057 fell from 1,150) and 7 fit 200; the other 3 landed just over 200 (204,
211, 234), so a soft-cap warning is expected now and then. The description caps flag 77%
(soft) and 12% (hard) of today's records; p10 is 23 words, so 25 is tight
but meant to be. On history, caps on every record would flag almost all of
them, so they apply only to records a change adds (operator's call).

**What changes.**

1. **Shape.** `kmctl new decision` (the library function `new_concept` in
   `packages/kmctl/src/kmctl/concepts.py`, whatever surface calls it after
   `kmctl-thin-cli`) writes a decision body with one HTML comment per
   section: Context, at most three sentences; Decision, one sentence "We
   chose X over Y because Z", optionally followed by one line
   "Also rejected: A, because ...; B, because ..." that gives each further
   rejected option a short reason (the spike's rewrites dropped them in 7 of
   10, and the operator found while labelling the gold set that records name
   rejected options without saying why); Consequences, at most three bullets;
   and, when the record supersedes another, an optional last `## Supersedes`
   section that the supersede tool writes (`kmctl-mcp-server`), which the
   template names but does not ask the writer to fill by hand; detail goes
   to a linked prototype or pull request. A comment above the sections holds
   the plain-language rule. The title is the decision as a sentence (the
   comment says so). The decision kind's `detail` in
   `packages/kmctl/src/kmctl/kinds.py` names the shape and caps, so
   `kmctl schema decision` says them. The first decision `kmctl init` writes
   (`FIRST_BODY` in `packages/kmctl/src/kmctl/scaffold.py`) and the sample in
   `docs/tutorials/get-started-with-kmctl.md` are rewritten in the shape, so
   a new user's first pull request passes the caps.
2. **Plain-language rule for records.** A short constraint in the
   `okf-bundle` rule (Claude copy
   `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`,
   Antigravity copy written by `scripts/sync_antigravity_rules.py`, and this
   repository's `.claude/rules/okf-bundle.md`): write for a teammate with 30
   seconds; short words; active voice; no jargon where a plain word works; no
   hedging; one idea per sentence; plus the shape (with the optional "Also
   rejected" line) and caps. The same words go
   in the template comment. It is kmctl's own short version, modelled on
   `.claude/rules/plain-language.md`.
3. **Caps in `kmctl check`** (check name `decision-length`). Body words
   count outside the front matter, before the first `## Supersedes`,
   `## Corrections` or (old form) `## Correction` heading, without HTML
   comments. A Correction does not count: it is appended later
   by `kmctl decision supersede` to an accepted record, and the cap judges a
   record as it was first written. Leaving the template comments out keeps unedited
   guidance from counting. The "Also rejected" line counts. So does an
   `## Amended` section, an old pattern: new records use Correction only, as
   `kmctl-decision-bar` says, so the counting rule does not change for it.
   Body over 200 words or `description` over 25 is a
   warning; body over 400 or `description` over 40 is an error. Each finding
   names the count, the cap and the fix ("cut it to the shape: Context in
   three sentences, one 'We chose X over Y because Z' sentence and an
   optional 'Also rejected' line, three
   Consequences; move detail to a prototype or the pull request"), per
   `.claude/rules/cli-interface.md`.
   **Scope (operator-decided).** The caps check new records only; an edit
   to an existing record is never checked. With `--base REF`, a record is new
   when its file was added since the branch split from REF. Without `--base`
   (pre-commit, a local run, a push to `main`), a record is new when it is
   untracked or added since `HEAD`. So this repository's 64 long records print
   nothing on any run; `kmctl decision accept`, a supersede, a Correction or a
   body edit never brings a record into scope; an agent's new record is caught
   at its first commit; and a push to `main` finds nothing. Outside a git
   repository every record counts as new. The added files come from
   `git diff --diff-filter=A`, beside `branch_changes` in
   `packages/kmctl/src/kmctl/review_due.py`; the `--base` option on
   `kmctl check` is the one `kmctl-accept-by-suggestion` adds; this ticket
   depends on it and reuses it. The reference page and the length
   messages name the `supersede` MCP tool, not a removed CLI verb, so
   `kmctl-thin-cli`'s grep test stays green. `action/knowledge-ci.sh` passes `--base`
   on every pull request run, whatever the drafts input.
4. **Docs and record.** A reference page,
   `new:docs/reference/decision-records.md`, gives the shape, the caps, what
   counts and the scope: new records only, never an edit to an existing one (facts, no steps; the when-to-write how-to belongs to
   `kmctl-decision-bar`). `docs/reference/commands.md` adds the
   `decision-length` findings under `kmctl check`. A new decision record,
   itself within the caps, records the change and cites the prototype.

**Outcome that shows it worked:** in a test repository whose base holds a
900-word accepted record, a branch that adds a 450-word record and accepts,
supersedes and edits the body of the old one gets exactly one `decision-length` error, on the
new record, and `kmctl check` without `--base` on the base commit reports no
`decision-length` finding; this repository's new decision record and the
`kmctl init` first decision pass the caps with no warning.

## Problems

- P1: `kmctl new decision` writes three empty sections with no shape, so records grow long (median 516 body words, 49 of 65 over 400) and the decision is hard to find
- P2: Neither kmctl's shipped rules nor the template say how a record should read, so records use long words, hedges and several ideas per sentence
- P3: Nothing checks a record's length: `description` runs to 75 words and bodies to 2,267, and `kmctl check` says nothing
- P4: No `docs/` page tells a user the shape and length a record must have, and no decision records the choice
- P5: A record collects any number of dated `## Correction, YYYY-MM-DD` headings, one per fix, so long-lived records end in a pile of headings; the operator asked on 2026-11-30 for one section, as for Supersedes

## Goals

- G1: A new decision record can be read in 30 seconds: one Decision sentence naming what was chosen over what and why, in plain words
- G2: A new record that is too long is flagged before merge, and an existing record, edited or not, never blocks a pull request
- G3: Every decision record has a fixed shape: Context, Decision, Consequences, then the optional `## Supersedes` and `## Corrections` sections, in that order

## Outcomes

### O1: The decision template writes the short shape and the plain-language rule
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/concepts.py`, `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/tests/test_new_concept.py`, `packages/kmctl/tests/test_schema.py`
- checked by: a test that a new decision's body holds the three section comments (three sentences, the "We chose X over Y because Z" sentence with the optional "Also rejected: A, because ...; B, because ..." line three bullets, and a note that the supersede tool writes an optional last `## Supersedes` section) and the plain-language comment, and that `kmctl schema decision` names the shape and caps
- seen by: operator

### O2: kmctl's okf-bundle rule copies carry the short plain-language rule for records
- kind: behaviour
- goal: G1
- fixes: P2
- needs: O1
- touches: `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `packages/kmctl/tests/test_apm_package.py`
- checked by: a test in `packages/kmctl/tests/test_apm_package.py` that finds the same rule sentences in every okf-bundle copy and in the template comment; `scripts/sync_antigravity_rules.py --check`
- seen by: operator

### O3: `kmctl check` warns and errors on decision length, only for records a change adds
- kind: behaviour
- goal: G2
- fixes: P3
- needs: none
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/review_due.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_check.py`, `kmctl check`
- checked by: tests on a git fixture: a new 450-word record errors and a new 250-word one warns; a 45-word and a 30-word `description` error and warn; a base record of 900 words that the branch accepts, supersedes, gives a Correction or edits in its body or `description` gets no finding; a Correction or HTML comment does not count, an "Also rejected" line and an `## Amended` section do; without `--base`, an untracked or newly staged long record errors and a committed one, edited or not, gives nothing; each message names count, cap and fix
- seen by: operator

### O4: The CI action scopes the length check to the pull request
- kind: support
- goal: G2
- fixes: P3
- needs: O3
- touches: `action/knowledge-ci.sh`, `packages/kmctl/tests/test_action.py`
- checked by: a test that the action passes `--base origin/$GITHUB_BASE_REF` on a pull_request event with `drafts: pass` as well as the other modes, and none on a push
- seen by: operator

### O5: The first decision `kmctl init` writes and the tutorial's sample follow the shape and pass the caps
- kind: support
- goal: G1
- fixes: P1
- needs: O1, O3
- touches: `packages/kmctl/src/kmctl/scaffold.py`, `docs/tutorials/get-started-with-kmctl.md`, `packages/kmctl/tests/test_init.py`
- checked by: a test that `kmctl init` then `kmctl check` in a fresh git repository gives no `decision-length` finding and that the first decision's Decision section is one "We chose ... over ... because ..." sentence
- seen by: operator

### O6: A docs reference page states the shape and caps, and a new decision records them
- kind: support
- goal: G1
- fixes: P4
- needs: O1, O3
- touches: `new:docs/reference/decision-records.md`, `docs/reference/README.md`, `docs/reference/commands.md`, `.okf/decisions/index.md`
- checked by: the page and the `kmctl check` section say the caps check new records only and never an edit; `kmctl check --fix` regenerates the index and passes, strict OKF validation passes, and the new record has no `decision-length` finding
- seen by: operator

### O7: A record's corrections go in one `## Corrections` section of dated lines
- kind: behaviour
- goal: G3
- fixes: P5
- needs: O1
- touches: `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `action/prompt.md`, `docs/tutorials/audit-your-repository-with-the-agent.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/reference/commands.md`, `packages/kmctl/tests/test_schema.py`, `packages/kmctl/tests/test_check.py`, `packages/kmctl/tests/test_apm_package.py`
- checked by: tests that `kmctl schema decision` names the sections Context, Decision, Consequences, then optional `## Supersedes` and `## Corrections` in that order, with `- YYYY-MM-DD: <fact>.` lines under Corrections; that the rule copies, the audit prompt and the three docs pages say a stale fact gets a dated line under `## Corrections` (no new heading); that `kmctl check` accepts old records' dated `## Correction, YYYY-MM-DD` headings as they are; and that the length caps skip `## Supersedes` and `## Corrections`. `kmctl-mcp-server` makes supersede write its line under the old record's `## Corrections`
- seen by: operator

## Could invalidate this plan

- The fixed shape may not hold what a reader needs from a real decision: if records rewritten into it lose the rejected alternative or the reason, or cannot fit 400 words without a linked prototype for most of them, the shape or the caps are wrong and O1, O3 and O5 change. Settled by spike:kmctl-short-decisions/1: 10 of 10 rewrites fit 400 words (max 234) and 7 of 10 fit 200; every Decision sentence kept the choice, one rejected option and the reason; the further rejected options 7 of 10 dropped now go on the optional "Also rejected" line.
