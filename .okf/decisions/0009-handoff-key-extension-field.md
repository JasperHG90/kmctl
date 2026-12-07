---
type: decision
title: "ADR 0009: handoff_key is kmctl's one OKF extension field"
description: "Superseded by ADR 0080. A handoff carries handoff_key, the Claude Code session id, so a second /handoff in one session updates the same concept; it is the only extension field kmctl writes, and invariant I4 now allows fields an ADR names."
generated:
  by: claude-opus/5.5
  at: 2026-10-15
tags: [adr, decision, okf, handoffs]
status: deprecated
verified:
  - by: human:jasper
    at: 2026-11-27T09:48:51Z
  - by: human:jasper
    at: 2026-11-27T20:41:20Z
---

# ADR 0009: handoff_key is kmctl's one OKF extension field

> Superseded by [ADR 0080](0080-kmctl-drops-handoffs.md) on 2026-12-02.

- Status: Accepted
- Date: 2026-10-15

## Context

`/handoff` run twice in one session should update one handoff, not add a
second (ADR 0008). That needs a key kmctl can match. The Claude Code session
id is available to the skill as `CLAUDE_CODE_SESSION_ID`. OKF v0.2 has no
field for it. Invariant I4 said kmctl uses only spec fields, and the
operator had said OKF extensions are fine as long as they stay few.

## Decision

- A handoff written by kmctl carries `handoff_key` in its front matter: the
  session id it was written in.
- I4 now reads: kmctl uses the spec's fields plus the extension fields an ADR
  names. `handoff_key` is the only one.

Rejected:

- Match on title. Two handoffs in one session with different titles would
  not be found, and two sessions with the same title would collide.
- Put the key in the file name. File names name an entity, and a session id
  in every name makes the section index unreadable.

## Consequences

- The okf validator accepts unknown keys, so bundles stay conformant.
- Adding any other extension field needs its own ADR.

## Correction, 2026-11-11

`handoff_key` is no longer the only extension field.
[ADR 0027](0027-the-bundle-opens-with-a-summary-that-kmctl-keeps-in-step.md)
added `checked` (`checked.at`, `checked.against`) on the summary, and
`src/kmctl/okf.py` lists both. The rule stands: each extension field needs
its own ADR.

Found by the first `kmctl audit checks` run over the whole bundle
([ADR 0038](0038-checks-are-step-data-that-kmctl-reruns-and-only-checks-that-notice-a-change-are-stored.md)).

## Corrections

- 2026-12-02: kmctl 2.0 ships no /handoff skill; kmctl's `new` MCP tool reads the session id and updates one handoff per session the same way.
- 2026-12-02: superseded by [ADR 0080](0080-kmctl-drops-handoffs.md).
