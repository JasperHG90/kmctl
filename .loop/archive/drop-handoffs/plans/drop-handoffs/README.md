---
type: plan
title: 'Plan: drop-handoffs'
description: Remove handoffs from kmctl in v2.1.0 (the new tool's handoff kind, the handoffs MCP tool, the briefing line, the rules and docs) and tell upgraders what to do with old .okf/handoffs/ files.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T15:29:43+00:00'
slug: drop-handoffs
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# drop-handoffs

Relayed from: none

## Intent

The `handoff` and `continue` skills went in v2.0.0, but kmctl still carries
handoffs everywhere else. The operator chose "Remove all"; v2.0.0 shipped
(2026-12-02 15:16 UTC) before this ticket was planned, so the operator chose
to ship the removal in v2.1.0, a minor release, knowing it breaks semver for
a v2.0 user of the `handoffs` tool. The release rule still asks for a guide
from the last final release: `new:docs/how-to/upgrade-from-v2-0-to-v2-1.md`.

In code: the `handoff` kind of the MCP `new` tool and its `key` argument
(with `SESSION_ID` / `CLAUDE_CODE_SESSION_ID`), the `handoffs` MCP tool and
`packages/kmctl/src/kmctl/handoffs.py`, the briefing's "State: N live
handoffs" line and its `.okf/` section line, `expired_handoffs` in
`review_due`, the `handoff` kind in `kinds.py` (so `schema` drops it),
`handoff_key` in `ALLOWED_FIELDS` (`okf.py`), the hook description "live
handoffs" (`plugin.py`, `packages/kmctl/apm/claude/.apm/hooks/hooks.json`),
the `.okf/handoffs/` row in the `kmctl init` block (`scaffold.py`), and the
`.okf/handoffs/` skip in the CI agent's scope (`action/agent.py`).
`pin.py`'s `handoff_pin` means "hand a command to the pinned kmctl" and
stays; so do okf's pinned `bundle-weaver` copy and the `backfill` skill,
whose "handoff points" is the plain English word.

In text: the shipped rules (`okf-bundle`, `docs-layout`, both harnesses,
with their pinned body sha256 in `test_apm_package.py` updated and the
reason added to its comment), the `write-docs` skill, this repo's
`.claude/rules` copies (edited, not replaced; `.agents/rules` regenerates, and APM's deployed copy under `.claude/hooks/claude/.apm/instructions/` is refreshed the way the repo refreshes it, not hand-edited),
`docs/`, `packages/kmctl/README.md`, `.github/prompts`, and this repo's
knowledge (`.okf/manifesto.md` section list and I4, `.okf/summary.md`,
`.okf/architecture/overview.md`, the `CLAUDE.md` / `AGENTS.md` block).
A draft decision record, written with kmctl's `new` tool, says kmctl no
longer has handoffs and supersedes ADR 0008 and ADR 0009 through the
`supersede` tool; ADR 0060 gets a dated (2026-12-02) Correction for the
dropped scope skip. No accepted record body is rewritten.

The v1.0-to-v2.0 guide stays as v2.0.0 shipped it. The new guide
`docs/how-to/upgrade-from-v2-0-to-v2-1.md` says handoffs are gone and tells a user with an existing `.okf/handoffs/` folder to
delete it, moving anything worth keeping into a practice or a proposal
first. kmctl does not refuse or warn on a leftover folder: `kmctl check`
already treats any `.okf/` folder as a plain section (the manifesto lets a
repository add its own), and leftover files keep the front matter okf
validated before. That keeps the check contract unchanged.

Measured today: 61 tracked files outside `.loop/`, `.okf/log.md`,
`.okf/prototypes/`, `.okf/decisions/` and `.github/release-notes/` name
handoffs, 93 lines of them in `packages/kmctl/src`. The outcome that shows
it worked: after the change `git grep -il handoff` over the same paths
lists only the upgrade guides (`docs/how-to/upgrade-from-v0-18-to-v1-0.md`
and the v1.0-to-v2.0 guide as history, the v2.0-to-v2.1 guide naming the removal), tests that assert the
removal, `pin.py`, and okf's own files (`bundle-weaver`, `backfill`, the
test fixture), and the kmctl lines count is 0 outside `pin.py`.

## Problems

- P1: kmctl's code still writes and lists handoffs: the `new` tool's `handoff` kind and `key`, the `handoffs` MCP tool, the briefing's live-handoffs line, `review_due`'s `expired_handoffs`, the `schema` kind and the `handoff_key` field
- P2: the shipped rules, the `write-docs` skill and the `kmctl init` block still tell agents to write handoffs in `.okf/handoffs/`
- P3: the docs say handoffs work and nothing says what to do with an existing `.okf/handoffs/` folder
- P4: this repo's own knowledge (manifesto, summary, architecture, ADR 0008 and 0009, its rules and `CLAUDE.md` block) describes handoffs as current

## Goals

- G1: kmctl v2.1.0 has no handoff feature anywhere a person or an agent meets it
- G2: a v2.0 user upgrading to v2.1 knows handoffs are gone and what to do with their `.okf/handoffs/` files

## Outcomes

### O1: kmctl's code no longer writes, lists or briefs handoffs
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/handoffs.py`, `packages/kmctl/src/kmctl/concepts.py`, `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/src/kmctl/review_due.py`, `packages/kmctl/src/kmctl/okf.py`, `packages/kmctl/src/kmctl/plugin.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/apm/claude/.apm/hooks/hooks.json`, `action/agent.py`, `packages/kmctl/tests/test_handoffs.py`, `packages/kmctl/tests/test_handoff_key.py`, `packages/kmctl/tests/test_mcp_server.py`, `packages/kmctl/tests/test_briefing.py`, `packages/kmctl/tests/test_new_concept.py`, `packages/kmctl/tests/test_okf_fields.py`, `packages/kmctl/tests/test_review_due.py`, `packages/kmctl/tests/test_schema.py`, `packages/kmctl/tests/test_help.py`, `tests/test_agent.py`
- checked by: tests that the `new` tool refuses kind `handoff`, the MCP server lists no `handoffs` tool, the briefing of a repo with a `.okf/handoffs/` file prints no handoff line, and `review_due` returns no `expired_handoffs`; `just test` passes
- seen by: calling code

### O2: The shipped rules, skill and init block stop naming handoffs
- kind: support
- goal: G1
- fixes: P2
- needs: O1
- touches: `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/claude/.apm/instructions/docs-layout.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/docs-layout.instructions.md`, `packages/kmctl/apm/.apm/skills/write-docs/SKILL.md`, `packages/kmctl/src/kmctl/scaffold.py`, `packages/kmctl/tests/test_apm_package.py`, `.claude/hooks/claude/.apm/instructions/*.md`
- checked by: `test_apm_package.py` with the new body sha256 and its comment naming this change, and a scaffold test that the init block has no `.okf/handoffs/` row
- seen by: operator

### O3: The docs and a v2.0-to-v2.1 upgrade guide say handoffs are gone and what to do with old ones
- kind: support
- goal: G2
- fixes: P3
- needs: O1
- touches: `new:docs/how-to/upgrade-from-v2-0-to-v2-1.md`, `docs/reference/mcp-tools.md`, `docs/reference/commands.md`, `docs/start-here.md`, `docs/explanation/where-kmctl-fits-in-knowledge-management.md`, `docs/explanation/why-one-hook-and-report-only-audits.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/tutorials/audit-your-repository-with-the-agent.md`, `packages/kmctl/README.md`, `tests/test_skills.py`
- checked by: a `tests/test_skills.py` assertion that the v2.0-to-v2.1 guide names the `handoffs` tool and `.okf/handoffs/` as removed; `kmctl check`
- seen by: operator

### O4: This repo's knowledge records the removal and stops describing handoffs as current
- kind: support
- goal: G1
- fixes: P4
- needs: O1
- touches: `.okf/manifesto.md`, `.okf/summary.md`, `.okf/architecture/overview.md`, `.okf/decisions/0008-handoffs-are-okf-concepts.md`, `.okf/decisions/0009-handoff-key-extension-field.md`, `.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md`, `.claude/rules/okf-bundle.md`, `.claude/rules/docs-layout.md`, `CLAUDE.md`, `AGENTS.md`, `.github/prompts/interactive-system.md`, `.github/prompts/issue-triage-system.md`, `.claude/settings.json`, `.claude/apm-hooks.json`, `tests/test_rules.py`, `packages/kmctl/tests/test_summary.py`
- checked by: `kmctl check`, okf strict validation in the pre-commit hooks, `test_summary.py`'s I4 assertion naming only `checked`, and a draft decision record superseding ADR 0008 and ADR 0009
- seen by: operator

## Could invalidate this plan

- none
