---
type: decision
title: "ADR 0080: kmctl drops handoffs"
description: "kmctl 2.1 removes the handoff kind, the handoffs tool and the briefing's handoff lines, so it writes no session notes into .okf/ at all."
tags: [decision]
generated:
  by: process:kmctl/1.0.0
  at: 2026-12-02T16:07:59Z
status: stable
sources:
  - resource: "packages/kmctl/src/kmctl/kinds.py"
  - resource: "packages/kmctl/src/kmctl/briefing.py"
  - resource: "packages/kmctl/src/kmctl/mcp_server.py"
verified:
  - by: human:JasperHG90
    at: 2026-12-02T17:06:31Z
---

# ADR 0080: kmctl drops handoffs

<!-- Write for a teammate who has 30 seconds. Use short words and the active voice. Use a plain word where one works, not jargon. Do not hedge. Put one idea in each sentence. The title is the decision as a sentence. Keep the body to 200 words and the description to 25: kmctl check warns past those, and again past 400 and 40. Put detail in a linked prototype or the pull request. -->

## Context

kmctl 2.0 dropped the /handoff and /continue skills, but kept the handoff
kind, the handoffs tool and the briefing's count of live handoffs. With no
skill to write or load them, they were left over, and the briefing still
spent words on them in every session.

## Decision

We chose to remove handoffs from kmctl in 2.1 over keeping the kind without
its skills, because nothing in kmctl drives them now and harnesses keep
session state themselves.

## Consequences

- The `new` tool loses kind `handoff` and its `key` argument, `handoff_key`
  is no longer an extension field, and the `handoffs` tool is gone.
- ADR 0009's rule stands: kmctl writes the spec's fields plus extension
  fields an ADR names, each in its own ADR; `checked` (ADR 0027) is now the
  only one.
- `kmctl check` treats a leftover `.okf/handoffs/` folder as a plain section;
  the v2.0-to-v2.1 guide says to move what matters and delete it.
- A minor release breaks a v2.0 user of the `handoffs` tool; the operator
  chose that over a v3.0.0 a day after v2.0.0.

## Supersedes

- [ADR 0008](0008-handoffs-are-okf-concepts.md): kmctl no longer writes or lists handoffs.
- [ADR 0009](0009-handoff-key-extension-field.md): with no handoff kind, handoff_key is no longer an extension field.

## Corrections

- 2026-12-04: `related` ([ADR 0083](0083-decision-records-follow-a-template-with-revisit-when-rfc-2119-key-words-and-a-related-field.md)) is a second extension field, so `checked` is no longer the only one.
- 2026-12-04: the 1.0.0 to 2.2.0 releases were withdrawn and 2.2.0 re-released as v1.0.0, so the release that drops handoffs is v1.0.0, and the guide is `docs/how-to/upgrade-from-v0-18-to-v1-0.md`, not a v2.0-to-v2.1 one.
