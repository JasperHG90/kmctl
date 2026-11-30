---
type: plan
title: 'Plan: kmctl-drop-log-writes'
description: kmctl stops appending to .okf/log.md from every verb and init stops creating one, leaving an existing log alone, with the rules, record and docs that describe it.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T13:12:17+00:00'
slug: kmctl-drop-log-writes
epic: kmctl-structure-only
depends_on: []
priority: null
schema_version: '2.0'
---

# kmctl-drop-log-writes

Relayed from: none

## Intent

Item 2 of .okf/proposals/kmctl-structure-only.md (not yet committed), decided
by the maintainer: kmctl stops appending to `.okf/log.md`. Git history is the
log, and every append lands at the same end of one file, so two open pull
requests that both add a line conflict there. `kmctl new`,
`kmctl decision accept`, `kmctl decision supersede`, `kmctl mv`, `kmctl init`
and, while it exists, `kmctl verify` write no log line, `init` creates no
`.okf/log.md`, and `append_log` in `packages/kmctl/src/kmctl/concepts.py` goes
once nothing calls it. An existing log is left alone: kmctl never rewrites or
deletes it, `log.md` stays a reserved name (it is OKF's, not kmctl's), and
`kmctl init` keeps the union merge line for `.okf/log.md` in
`.gitattributes`, so a log people still append to by hand merges as today.

Each line that describes a log line kmctl writes changes here too: the
okf-bundle rule's `the-log-records-lifecycle-events-only` constraint (Claude
Code and Antigravity copies) is replaced by one saying kmctl writes no log and
an existing log is left alone; the verbs' help text, the `docs/` pages, the
package README, the overview's verb table and the summary drop their log
lines, and so does the shipped handoff skill, which says kmctl writes "the
log line". A decision record says why. `scaffold._write_first_decision`
reads and rewrites `.okf/log.md` after `new_concept`; it stops touching the
log, since `init` no longer creates one. Split from `kmctl-cut-ceremony` on
2026-11-30.

No dependency. Shared files: `kmctl-cut-ceremony` rewrites `accept.py` and
removes `verify.py`, and also drops accept's log line; whichever lands
first removes it. `kmctl-cut-ceremony` and `kmctl-drop-summary-ack` edit
other lines of the same okf-bundle rule copies, `docs/reference/commands.md`,
`.okf/architecture/overview.md` and `.okf/summary.md`.

Measured on this repository (main, first-parent, since 2026-10-01): 67 of
194 non-loop commits touched `.okf/log.md`, one merge-conflict site that git
history already covers.

Outcome that shows it worked: on a repository with an `.okf/log.md`,
creating a concept, accepting a decision, superseding one, renaming a concept
and running `kmctl init` leave the log byte for byte unchanged, and
`kmctl init` on an empty repository writes no `.okf/log.md`. The tests drive
the library functions behind those verbs (`new_concept`, the accept function,
supersede, mv) and `kmctl init`, which `kmctl-thin-cli` keeps, so they hold
whichever of the two tickets lands first (review finding p2, plan round 2).

## Problems

- P1: kmctl appends a line to `.okf/log.md` from `new`, `decision accept`, `decision supersede`, `mv`, `init` and `verify`, so a third of the commits here touch one merge-conflict site that git history already covers
- P2: The okf-bundle rule, the verbs' help, ADR 0049, the overview, the summary and docs pages describe the log lines kmctl writes, so they would contradict the code once it stops

## Goals

- G1: kmctl writes nothing to `.okf/log.md`, and an existing log is left alone
- G2: Rules, help, ADRs and docs say kmctl writes no log

## Outcomes

### O1: kmctl writes nothing to `.okf/log.md`
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/concepts.py`, `packages/kmctl/src/kmctl/supersede.py`, `packages/kmctl/src/kmctl/mv.py`, `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/src/kmctl/accept.py`, `packages/kmctl/src/kmctl/verify.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_init.py`, `packages/kmctl/tests/test_mv.py`, `packages/kmctl/tests/test_supersede.py`, `packages/kmctl/tests/test_new_concept.py`, `packages/kmctl/tests/test_decision_accept.py`
- checked by: tests that the library functions behind `new`, `decision accept`, `decision supersede` and `mv`, and `kmctl init` (and `verify`, if it still exists), leave an existing `.okf/log.md` byte for byte unchanged; that `init` on an empty repository writes no `.okf/log.md` and its first decision (`scaffold._write_first_decision`, which reads the log today) is written without error and still writes the union merge lines; that `mv` still skips the log when it rewrites links; that no kept verb's help or `--json`, nor any MCP tool description once `kmctl-mcp-server` lands, names a log line
- seen by: operator

### O2: A decision record: kmctl writes nothing to the log
- kind: support
- goal: G2
- fixes: P2
- needs: O1
- touches: `.okf/decisions/*.md`, `kmctl decision supersede`
- checked by: the new record supersedes ADR 0049 and says what of ADR 0051 (the union merge) stays; `kmctl check` and strict OKF validation pass
- seen by: operator

### O3: The okf-bundle rule says kmctl writes no log
- kind: support
- goal: G2
- fixes: P2
- needs: O1
- touches: `.claude/rules/okf-bundle.md`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`
- checked by: the Claude Code and Antigravity copies change (no OpenCode copy): the constraint `the-log-records-lifecycle-events-only` and the "`log.md` records lifecycle events only" sentence are replaced by one constraint saying kmctl writes no log, git history is the record, and an existing log is left alone; `tests/test_rules.py` and `packages/kmctl/tests/test_apm_package.py` pass
- seen by: operator

### O4: The overview, summary, docs pages and shipped skills stop describing log lines kmctl writes
- kind: support
- goal: G2
- fixes: P2
- needs: O1, O2
- touches: `.okf/architecture/overview.md`, `.okf/summary.md`, `docs/reference/commands.md`, `docs/tutorials/get-started-with-kmctl.md`, `docs/how-to/accept-or-drop-draft-decisions-before-review.md`, `packages/kmctl/README.md`, `packages/kmctl/apm/.apm/skills/handoff/SKILL.md`
- checked by: the overview's verb table and the summary's "Prompts may, code must" line name no log line; the handoff skill says kmctl writes the front matter and the index entry, with no log line; `packages/kmctl/tests/test_docs.py` passes; a grep over `docs/`, `packages/kmctl/README.md` and the shipped skills under `packages/kmctl/apm/` finds no sentence saying a kmctl verb or `init` writes to `.okf/log.md`; `kmctl check` passes and `kmctl check --fix` leaves the docs indexes current
- seen by: operator

## Could invalidate this plan

- none
