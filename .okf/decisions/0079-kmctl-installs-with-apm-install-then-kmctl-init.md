---
type: decision
title: "ADR 0079: kmctl installs with apm install then kmctl init"
description: "kmctl update goes; an install is apm install then kmctl init, and okf comes as four pinned skill folders, not the okf-skills package."
tags: [decision]
generated:
  by: process:kmctl/1.0.0
  at: 2026-12-02T12:12:13Z
status: stable
sources:
  - resource: "packages/kmctl/apm/apm.yml"
  - resource: "packages/kmctl/src/kmctl/doctor.py"
verified:
  - by: human:JasperHG90
    at: 2026-12-02T13:43:51Z
---

# ADR 0079: kmctl installs with apm install then kmctl init

<!-- Write for a teammate who has 30 seconds. Use short words and the active voice. Use a plain word where one works, not jargon. Do not hedge. Put one idea in each sentence. The title is the decision as a sentence. Keep the body to 200 words and the description to 25: kmctl check warns past those, and again past 400 and 40. Put detail in a linked prototype or the pull request. -->

## Context

APM 0.39 refuses kmctl v1.0's inline hook command and parks okf-skills as a
Claude Code plugin, so a fresh install got neither. With the hooks as scripts and nothing for kmctl to take out of an
install, `kmctl update` had no work left beyond what `kmctl init` does.

## Decision

We chose to drop `kmctl update`, install with `apm install` then
`kmctl init`, and depend on okf's four skill folders over the okf-skills
package, because the folders install as plain skills at both scopes on APM
0.33.0 and 0.39.3 with no approval.

Also rejected: keeping okf-skills as a plugin with `apm approve`, because
approving one package turns on APM's approval for every package and parks
kmctl's own hook and MCP servers.

## Consequences

- An install made with APM 0.33.0 switches once:
  `docs/how-to/upgrade-from-v1-0-to-v2-0.md`; doctor fails until it does.
- kmctl ships copies of okf's two agents, which APM cannot install from
  okf; a test keeps them equal to okf's commit.
- This replaces the install step of
  [ADR 0075](0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md);
  okf's Stop check no longer arrives in either harness.

## Corrections

- 2026-12-03: the 1.0.0 to 2.2.0 releases were withdrawn and 2.2.0 re-released as v1.0.0, so the APM switch and the dropped skills are now in `docs/how-to/upgrade-from-v0-18-to-v1-0.md`, the one upgrade guide; `upgrade-from-v1-0-to-v2-0.md` is gone.
- 2027-01-01: opencode installs through `scripts/install_opencode.py`, run from a kmctl checkout, not with `apm install` then `kmctl init` ([ADR 0090](0090-opencode-gets-an-installer-route-beside-the-removed-apm-target.md)).
