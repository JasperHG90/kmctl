---
type: decision
title: "ADR 0090: opencode gets an installer route beside the removed APM target"
description: "opencode installs through scripts/install_opencode.py run from a kmctl checkout, not as an APM target; keeping it an APM target was the rejected alternative."
tags: [decision]
generated:
  by: process:kmctl/1.4.0
  at: 2026-12-31T00:00:00Z
status: stable
sources:
  - resource: "scripts/install_opencode.py"
  - resource: "opencode/kmctl.js"
  - resource: "packages/kmctl/src/kmctl/doctor.py"
related:
  - /decisions/0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md
verified:
  - by: human:JasperHG90
    at: 2026-12-31T13:19:52Z
---

# ADR 0090: opencode gets an installer route beside the removed APM target

## Context

[ADR 0075](0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md)
removed OpenCode as an install target: nobody ran it, and two install
surfaces drift apart. Now the operator runs
[opencode](https://opencode.ai) and wants what the APM route gives the other
harnesses there: kmctl's skills and rules, okf's skills and agents, the two
MCP servers, and the session briefing. opencode 2.0.24 and later read plugins
through a plugin API that registers all of it in one file.

Who this affects: everyone who runs opencode with kmctl, and whoever maintains
`apm.yml` and `kmctl doctor`.

## Decision

opencode installs through a route beside APM. We rejected reinstating
OpenCode as an APM target, because the removal stands and APM has no opencode
target to add it to; an installer run from a kmctl checkout does the same job
with no dependency on APM's release train.

- opencode **MUST NOT** appear as a target in any `apm.yml`.
- `scripts/install_opencode.py` **MUST** stage the payload into
  `$XDG_DATA_HOME/kmctl/opencode` and link one plugin into
  `$XDG_CONFIG_HOME/opencode/plugins/`. It **MUST** be idempotent, **MUST**
  refuse a file it did not write outside a payload an earlier install has
  already marked, and **MUST** take `--dest DIR` and `--uninstall`.
- The plugin **MUST** be one hand-written ESM file, `opencode/kmctl.js`, that
  registers skills, agents, MCP servers and the briefing through the plugin
  API. It **MUST NOT** write `opencode.json`.
- With kmctl missing or failing, the plugin **MUST** add nothing, break
  nothing, and warn once.
- `kmctl doctor` **MUST** report the install by reading the files the
  installer writes, and **MUST** pass when opencode is not installed.

## Consequences

- The CLI installs separately, `uv tool install`; the installer never installs
  it.
- okf's four skills download at the commit `plugin.py` pins. When kmctl moves
  the pin, re-run the installer; until then `kmctl doctor` fails the install
  as stale, by name.
- Project and user links together would load the plugin twice, so doctor
  fails on more than one link.
- The payload and its wiring live outside the repository, so a checkout can
  be deleted after install without breaking a session.

## Revisit when

APM gains an opencode target, or opencode's plugin API stops covering what
the installer stages; either way this record is superseded, not amended.

## Corrections

- 2026-12-31: doctor calls the payload stale when the kmctl version that staged
  it differs, not only the okf commit. Under a project's pinned kmctl that
  difference warns instead of failing for the payload all projects share; a
  payload linked only from the project's own `.opencode` still fails.
- 2027-01-01: opencode gets no knowledge rules, though the Context says it wants them: the payload holds kmctl's two skills, okf's four skills and two agents, the two MCP servers and the briefing.
- 2027-01-01: with kmctl missing or failing, only the briefing adds nothing and warns once. The plugin still registers the skills, agents and MCP servers.
