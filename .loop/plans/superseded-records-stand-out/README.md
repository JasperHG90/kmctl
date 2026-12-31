---
type: plan
title: 'Plan: superseded-records-stand-out'
description: Make a superseded decision record hard to mistake for a live one, in the record, the decisions index and okf's search.
tags:
- plan
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T11:15:37+00:00'
slug: superseded-records-stand-out
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# superseded-records-stand-out

Relayed from: none

## Intent

Agents keep acting on superseded decision records. 25 of the 85 records in
`.okf/decisions/` are `status: deprecated`, and each says so only in a line at
its end: 20 carry an old `Superseded by [ADR N](...)` line and 5 the dated
`- YYYY-MM-DD: superseded by [ADR N](...).` line that
`packages/kmctl/src/kmctl/supersede.py` writes under `## Corrections`. 8 of
the 25 also open with a body line `- Status: Accepted` under the title. The
decisions index (`.okf/decisions/index.md`, written by `section_index` and
`_concept_entry` in `packages/kmctl/src/kmctl/checks.py`) lists them among
live records, marked only by " (superseded by ADR N)" at the end of the line.

Search is not kmctl's code. The `bundle` MCP server in `.mcp.json` runs
okf_mcp.py from scaccogatto/okf-skills, pinned at a8b96420 in
`packages/kmctl/apm/apm.yml`. Its `search_concepts` sorts by match tier
(metadata above body), then by id, so an older record always lists before a
newer one in the same tier, and a deprecated record is always older than the
record that replaced it. Per CLAUDE.md, what apm.yml installs from another
repository changes there, so demoting or hiding deprecated records in search
is an upstream change plus a pin bump here. What kmctl can do now is change
what the search card shows: the card carries `title`, `description` and
`status`, and kmctl writes the description.

This ticket:

- has `supersede` write the superseded-by line directly under the record's
  `#` title, where a reader starts, instead of under `## Corrections`;
- has `kmctl check --fix` add that top line to an existing deprecated record
  that has a superseded-by line but no top line, leaving the old line where
  it is, so this repository's 25 records and every user's bundle get it from
  the tool they already run;
- has `supersede` (and the same `check --fix` pass) start the old record's
  front matter `description` with "Superseded by ADR N.", so a search card
  says it;
- lists deprecated records under their own `## Superseded` heading after the
  live ones in each decisions index, written by `check --fix`. `kmctl check`
  keeps judging only which entries an index lists, not their order or
  section, so an upgrade fails nobody's CI before they run `--fix`;
- adds a rule to the SessionStart briefing kmctl injects
  (`packages/kmctl/src/kmctl/briefing.py`, `RULES`): a search result or record
  with `status: deprecated` is superseded, so follow its superseded-by link
  and act on the live record. The search order is not kmctl's, but what
  agents are told on every session start is. The worst-case briefing is 476
  of its 500 tokens (`TOKEN_BUDGET`, manifesto invariant I3), so the rule's
  rendered line stays within 80 characters, such as `- superseded: A
  deprecated record is replaced; act on the one its top line names.`; if
  the budget test still fails, a clause of `ROUTING` is cut to make room. The
  budget does not rise;
- leaves the upstream ranking change (deprecated concepts after live ones in
  okf-skills, now ekar-is/okf-skills, where this account can only read) as a
  follow-up the operator files; kmctl moves its pin once it lands.

Accepted records keep their text (ADR 0071, the
accepted-records-keep-their-text constraint in
`packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`).
Every write here adds a line or edits front matter; none changes or removes an
existing body line, and `check_rewrites` compares neither added lines nor front
matter, so it stays silent. These are tool writes, as the Corrections line is
today. The rule text changes from "the section is the record's last" for the
superseded-by line to "directly under the title", in the Claude and
Antigravity copies.

Measured effect, over this repository's bundle and its session logs
(`~/.claude/projects/-home-vscode-workspace/`, 33 sessions and their
subagents):

- Real history: agents called `search_concepts` 3 times, 1 with a real query
  ("kmctl verify", limit 6). Today that query returns deprecated records ahead
  of the live ADR 0067. `Read` opened decision records 19 times, 1 of them a
  record now deprecated. The record and index changes reach all 25 deprecated
  records (100%).
- Search, measured on the 25 superseded/superseding pairs: 120 one-word
  queries built from the replacing record's title words. 89 return both
  records, and in 38 the superseded record ranks above its replacement (22 of
  25 pairs have at least one such query). The description marker changes the
  card in all 38 but the order in none. The order changes in 38 of 38 only
  once the upstream ranking change lands (the ceiling).

The outcome that shows it worked: after `kmctl check --fix` on this
repository, each of the 25 deprecated records' first body line under its
title names the record that replaced it, the index lists them under
`## Superseded`, and `search_concepts "kmctl verify"` shows "Superseded by ADR
0067." in each deprecated card's description.

The ticket strip-adr-template-comments is building and also touches
`packages/kmctl/src/kmctl/checks.py`. That is a merge to resolve, not a
dependency. The stub decision-supersedes-front-matter may later move the
supersession link into front matter; the top body line here stays useful
because okf's search card and `read_concept` show the body and the
description, not new front matter fields.

## Problems

- P1: okf's `search_concepts` ranks by match tier then id, so a superseded record lists above its replacement (38 of 120 replacement-title queries here), and kmctl does not own that code.
- P2: A search card shows a superseded record's description unchanged, so only its `status` field marks it as superseded.
- P3: The superseded-by line sits at the end of the record (all 25 deprecated records), after a body that 8 of them open with `- Status: Accepted`, so a reader who stops early takes the record as current.
- P4: The decisions index lists deprecated records among the live ones, marked only by a trailing " (superseded by ADR N)".

## Goals

- G1: An agent reading search results can tell a superseded record from a live one, and finds the live one first.
- G2: A reader who opens a superseded record learns it is superseded before reading its body.
- G3: A reader scanning the decisions index sees the live decisions apart from the superseded ones.

## Outcomes

### O1: supersede writes the superseded-by line directly under the old record's title
- kind: behaviour
- goal: G2
- fixes: P3
- needs: none
- touches: `packages/kmctl/src/kmctl/supersede.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/tests/test_supersede.py`, `docs/reference/mcp-tools.md`, `docs/reference/decision-records.md`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`
- checked by: test_supersede tests that the line sits right under the `#` title, a part supersede words it for the part, the index marker still reads it, and `check_rewrites` on the result reports nothing
- seen by: operator

### O2: kmctl check --fix adds the top line to existing deprecated records that lack it
- kind: behaviour
- goal: G2
- fixes: P3
- needs: O1
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/tests/test_check.py`, `.okf/decisions/0*.md`, `docs/reference/commands.md`
- checked by: a test_check test on an old-style and a dated-line deprecated record, rerun to show it changes nothing the second time, and `kmctl check --fix` here adding the line to all 25 with `kmctl check --base origin/main` reporting no rewrite
- seen by: operator

### O3: The old record's description starts with "Superseded by ADR N." so search cards show it
- kind: behaviour
- goal: G1
- fixes: P2
- needs: O2
- touches: `packages/kmctl/src/kmctl/supersede.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/tests/test_supersede.py`, `packages/kmctl/tests/test_check.py`, `.okf/decisions/0*.md`
- checked by: tests that supersede and check --fix prefix the description once, and okf's search_concepts on this bundle returning the prefix for every deprecated card on "kmctl verify"
- seen by: operator

### O4: The decisions index lists deprecated records under their own Superseded heading
- kind: behaviour
- goal: G3
- fixes: P4
- needs: none
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/tests/test_check.py`, `.okf/decisions/index.md`
- checked by: a test_check test that section_index writes live entries first and deprecated ones under `## Superseded`, round-trips unchanged, and strict OKF validation passes; check does not fail an index in the old flat order
- seen by: operator

### O5: okf-skills ranks deprecated concepts after live ones, and kmctl moves its pin
- kind: follow-up
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/apm/apm.yml`, `.mcp.json`
- checked by: the operator files the issue upstream (this account has read access only); after it merges, the pin bump with "kmctl verify" returning ADR 0067 above every deprecated record
- seen by: operator

### O7: The SessionStart briefing tells agents to follow a deprecated record's superseded-by link
- kind: behaviour
- goal: G1
- fixes: P2
- needs: none
- touches: `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/tests/test_briefing.py`
- checked by: a test_briefing test that the briefing carries the rule, its rendered line is at most 80 characters, and the worst-case briefing stays within TOKEN_BUDGET
- seen by: operator

### O6: A draft decision record says where supersession marks go and that tools may add them to accepted records
- kind: support
- goal: G2
- fixes: P3
- needs: O1, O2, O3, O4
- touches: `kmctl new`, `.okf/decisions/index.md`
- checked by: kmctl check and strict OKF validation pass with the draft present
- seen by: operator

## Could invalidate this plan

- R1: A line added under the `#` title and a changed `description` on an accepted record may trip a check kmctl or kmaudit runs on accepted records (check_rewrites, the decision length and shape checks, accepted_text and CI's accept-only skip, kmaudit's record readers, strict OKF validation); if one treats it as a rewrite, the top-line and description approach is wrong. Settled by spike:superseded-records-stand-out/1: on ADR 0023, 0059 and a stable control (0001), `kmctl check --base`, `kmctl check` and strict OKF validation report nothing new, kmaudit's section reader reads all three, and CI has no accept-only skip to misjudge it (the only skip, `scripts/release.py check-range`, gives such a commit full CI).
- R2: A `## Superseded` heading in a decisions index may break a reader of that index (okf's validator and MCP server, kmctl's decisions tool, scaffold, kmaudit) or section_index's rebuild, which keeps only the lines above the first list item; if so, the index needs a marker instead of a section. Settled by spike:superseded-records-stand-out/2: a sectioned index passes strict OKF validation and `kmctl check`; okf_mcp returns it verbatim and skips index.md in its walk, kmaudit skips it, and the decisions tool, mv and scaffold do not parse its order. Stock `check --fix` flattens it, so `section_index` in checks.py changes; a prototype writes the same bytes on a second run.
