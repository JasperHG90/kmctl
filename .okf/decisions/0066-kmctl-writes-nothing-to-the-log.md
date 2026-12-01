---
type: decision
title: "ADR 0066: kmctl writes nothing to the log"
description: "No kmctl verb appends to .okf/log.md and kmctl init creates none; git history is the record, and an existing log is left alone."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T13:57:25Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/concepts.py"
  - resource: "packages/kmctl/src/kmctl/scaffold.py"
  - resource: "packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md"
---

# ADR 0066: kmctl writes nothing to the log

## Context

[ADR 0049](0049-the-log-records-lifecycle-events-only.md) cut the lines kmctl
wrote to `.okf/log.md` down to lifecycle events: `kmctl new`, `kmctl init`,
`kmctl mv`, `kmctl decision accept`, `kmctl decision supersede` and
`kmctl verify` each still appended one. Every such line lands at the same
end of one file, so two open pull requests that both create, rename or
accept a concept still conflict there. The union merge of
[ADR 0051](0051-kmctl-init-sets-a-union-merge-for-the-log-and-the-indexes.md)
settles that in a local merge, but GitHub does not read `.gitattributes`, so
the pull request page still reports it.

On this repository's main branch, 67 of the 186 first-parent commits from
2026-10-01 to the morning of 2026-11-30 that changed a file outside `.loop/`
touched `.okf/log.md` (`git log --first-parent`), about a third. Git
history already records each of those changes with its author and date, and
a page's `verified` front matter records who checked it. The log repeats
both, in the one place pull requests collide.

The maintainer chose to drop the log writes as item 2 of the
[kmctl structure-only proposal](../proposals/kmctl-structure-only.md).

## Decision

kmctl writes nothing to `.okf/log.md`.

- **No verb appends a line.** `kmctl new` (a handoff update included),
  `kmctl decision accept`, `kmctl decision supersede`, `kmctl mv`,
  `kmctl init` and `kmctl verify` write no log line. `kmctl init` creates no
  `.okf/log.md`. `append_log` is gone from `kmctl.concepts`.
- **An existing log is left alone.** kmctl never rewrites or deletes one,
  and `kmctl mv` still leaves it out of the links it rewrites and the lines
  it lists. `log.md` stays a reserved name, because OKF reserves it, not
  kmctl.
- **The rules say so.** The okf-bundle rule's constraint
  `the-log-records-lifecycle-events-only` becomes `kmctl-writes-no-log`, in
  the rules kmctl installs for Claude Code and Antigravity and in this
  repository's own rule.
- **The union merge of ADR 0051 stays.** `kmctl
  init` still writes `merge=union` for `.okf/log.md` beside the indexes in
  `.gitattributes`, so a log people still append to by hand merges as it did.
  The indexes keep their union merge for the reason ADR 0051 gave.

Rejected:

- **Keeping the lifecycle lines of ADR 0049.** They are the remaining source
  of log conflicts, and git history holds the same facts.
- **Deleting or emptying an existing log.** The lines in it are history
  someone may still read, and OKF, not kmctl, owns the file name.
- **Dropping the union merge line for `.okf/log.md`.** A repository that
  keeps appending to its log by hand would lose the merge it relies on, for
  no gain.

## Consequences

- **A pull request no longer touches the log through kmctl,** so two open
  pull requests no longer conflict there unless people write to it by hand.
- **The log stops growing.** To see what changed a concept, or when a
  decision was accepted, read its git history. A reader who used the log for
  that has to switch.
- **Existing lines stay,** including this repository's own log, which keeps
  every line written before this decision.
- **A new bundle has no log.** `kmctl check` and OKF validation need none.
- **Until `verified` lands, an accept names nobody in the repository.**
  `kmctl decision accept` still prints the `--by` person, but stores it
  nowhere: the commit author may be the agent. The `kmctl-cut-ceremony`
  ticket closes this by writing a `verified` entry naming the person.
- **Older records that say a log line records an event** (ADR 0011, 0023,
  0027, 0031, 0050) each carry a one-line Correction pointing here.

## Supersedes

- [ADR 0049](0049-the-log-records-lifecycle-events-only.md): its lifecycle lines were the last log writes, and git history holds the same facts.
