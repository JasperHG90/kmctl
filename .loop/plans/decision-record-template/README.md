---
type: plan
title: 'Plan: decision-record-template'
description: New decision records get a fuller template with RFC 2119 key words, a Revisit when section and a 500-word target.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-04T07:21:07+00:00'
slug: decision-record-template
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# decision-record-template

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

The operator finds today's 200/400-word decision records lose context. A new
record kmctl's `new` tool writes (kind `decision`) gets a fuller template:
`## Context` with a `### Who this affects` subsection; `## Decision`
(what, why, why over the alternatives, one or two sentences each, then each
requirement as its own bullet, with requirements in the RFC 2119 key words **MUST**,
**MUST NOT**, **SHOULD**, **SHOULD NOT**, **MAY** in bold capitals, as RFC
8174 reads them); `## Consequences` with `### What becomes easier`,
`### What becomes harder` and `### Risks we accept`; then `## Revisit when`,
one to three bullets. No "In short" callout: `description` covers it.
Related ADRs, proposals and prototypes go in a new front matter field,
`related`: a list of paths from `.okf/` with a leading `/`, such as
/decisions/0012-slug.md. The operator chose this over a body callout and
then a `## Related work` section. It is a kmctl extension field, so under
invariant I4 (`.okf/manifesto.md`) it joins `ALLOWED_FIELDS` in
`packages/kmctl/src/kmctl/okf.py` and the superseding ADR names it; the `new`
tool writes `related: []` on a decision, `kmctl check` fails an entry that is
not such a path or does not exist (check `related`), and the `mv` tool
(`packages/kmctl/src/kmctl/mv.py`) rewrites an entry that points at a
concept it moves. The
`decision-length` check warns over 500 body words and again over 700; 500 is
a target, a warning only (the operator lowered it from 700 during review). Description caps stay 25 and 40. Existing records
are untouched. The template comments, `kmctl schema decision`, the `kmctl
check` help, the `okf-bundle` rule (`packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`,
`packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`
and its installed copies `.claude/rules/okf-bundle.md` and
`.claude/hooks/claude/.apm/instructions/okf-bundle.instructions.md`), the
length warning's fix text, `docs/reference/decision-records.md`,
`docs/reference/commands.md` and
`docs/how-to/decide-whether-a-choice-needs-a-decision-record.md` all state the
new shape. `kmctl init` moves too: the first decision it writes (ADR 0001,
`FIRST_BODY` in `packages/kmctl/src/kmctl/scaffold.py`) follows the new
template, and the duty text it writes into agent files (this repo's
`AGENTS.md` and `CLAUDE.md` included) names the new sections; the tutorial
sample in `docs/tutorials/get-started-with-kmctl.md` matches. Once the code
is in, a draft ADR written in the new template supersedes ADR 0073
(`.okf/decisions/0073-new-decision-records-are-short-plain-and-capped-in-length.md`).

It worked when `kmctl new decision` writes the new skeleton, a 450-word new
record passes `kmctl check` with no warning, a 550-word one warns naming the
500-word cap, `kmctl accept` refuses a record whose Consequences
subsections or Revisit when are still empty, and `kmctl check` fails a
`related` entry that does not exist.

## Problems

- P1: The decision template caps the body at 200 words and three short sections, which drops context the team needs later.
- P2: Records state requirements in loose words, so a reader cannot tell a rule from a suggestion.
- P3: A record says nothing about what would make the team reopen the choice.
- P4: The rule, the reference and how-to pages, the schema, the length warning's fix text and ADR 0073 describe the old shape and caps.
- P5: `kmctl init` writes its first decision and the agent-file duty text in the old shape.
- P6: A record has no structured place to name the ADRs, proposals and prototypes it relates to, so nothing checks those links or keeps them current when a concept moves.

## Goals

- G1: A new decision record carries the context, requirement levels and revisit signals a later reader needs, in about 500 words.
- G2: Every surface that describes a decision record states the same shape and caps.

## Outcomes

### O1: The new tool writes the new decision skeleton with its section comments
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/src/kmctl/concepts.py`, `packages/kmctl/tests/test_new_concept.py`
- checked by: a test that the new tool writes Context, the optional Related work section, Decision, Consequences with its three ### subsections, and Revisit when, each with its comment
- seen by: calling code

### O2: Decision comments ask for RFC 2119 key words in bold capitals
- kind: support
- goal: G1
- fixes: P2
- needs: O1
- touches: `packages/kmctl/src/kmctl/kinds.py`
- checked by: a test that the Decision comment names RFC 2119 and RFC 8174 and the five key words
- seen by: calling code

### O3: The skeleton ends with a Revisit when section that accept requires filled
- kind: support
- goal: G1
- fixes: P3
- needs: O1
- touches: `packages/kmctl/src/kmctl/accept.py`, `packages/kmctl/tests/test_decision_accept.py`
- checked by: tests that accept refuses a record with an empty Revisit when or an empty Consequences subsection, and accepts a filled one
- seen by: operator

### O4: decision-length warns over 500 and 700 body words
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_check.py`
- checked by: tests that a new 450-word record passes, 550 words warns naming 500, 750 words warns naming 700
- seen by: operator

### O5: The rule, reference page and schema state the new shape, and a draft ADR supersedes ADR 0073
- kind: support
- goal: G2
- fixes: P4
- needs: O1, O4
- touches: `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `.claude/hooks/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/src/kmctl/checks.py`, `docs/reference/decision-records.md`, `docs/reference/commands.md`, `docs/how-to/decide-whether-a-choice-needs-a-decision-record.md`, `.okf/decisions/0073-new-decision-records-are-short-plain-and-capped-in-length.md`
- checked by: `kmctl schema decision` output, the apm package tests, and `kmctl check`
- seen by: operator

### O6: kmctl init writes its first decision in the new template and duty text naming the new sections
- kind: support
- goal: G2
- fixes: P5
- needs: O1
- touches: `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/tests/test_init.py`, `docs/tutorials/get-started-with-kmctl.md`, `AGENTS.md`, `CLAUDE.md`
- checked by: a test that kmctl init's ADR 0001 has the new sections and subsections and passes accept's filled-in check, and that the duty text names Revisit when
- seen by: operator

### O7: Decisions list related concepts in a checked related front matter field
- kind: behaviour
- goal: G1
- fixes: P6
- needs: O1
- touches: `packages/kmctl/src/kmctl/okf.py`, `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/src/kmctl/concepts.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/mv.py`, `packages/kmctl/tests/test_check.py`, `packages/kmctl/tests/test_mv.py`
- checked by: tests that the new tool writes `related: []`, the schema lists `related`, kmctl check fails a missing or non-`/` entry and passes a real one, and mv rewrites an entry pointing at the concept it moves
- seen by: operator

## Could invalidate this plan

- Existing accepted records could fail `kmctl check` or strict OKF validation once the decision kind lists a new section, forcing edits to accepted records. Settled: they pass (spike:decision-record-template/1).
- A `related` front matter key could fail strict OKF validation, kmctl check, kmaudit or okf's MCP server, which would rule out a front matter field. Settled: all pass and okf's server returns the list (spike:decision-record-template/3; spike:decision-record-template/2 was a setup failure). okf's graph does not draw `related` as edges; the ADR records that cost.
