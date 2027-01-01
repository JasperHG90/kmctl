---
type: decision
title: "ADR 0091: Hermes installs kmctl's APM package folder as a native plugin"
description: "Hermes installs packages/kmctl/apm with hermes plugins install, as a native plugin; a portable plugin and a separate installer were the rejected alternatives."
tags: [decision]
generated:
  by: process:kmctl/1.4.0
  at: 2027-01-01T14:59:26Z
status: stable
sources:
  - resource: "packages/kmctl/apm/plugin.yaml"
  - resource: "packages/kmctl/apm/__init__.py"
related:
  - /decisions/0014-apm-is-the-only-install-route.md
  - /decisions/0090-opencode-gets-an-installer-route-beside-the-removed-apm-target.md
verified:
  - by: human:JasperHG90
    at: 2027-01-01T18:35:53Z
---

# ADR 0091: Hermes installs kmctl's APM package folder as a native plugin

## Context

[Hermes Agent](https://github.com/NousResearch/hermes-agent) is not an APM
target, so neither the APM route ([ADR 0014](0014-apm-is-the-only-install-route.md))
nor the opencode installer
([ADR 0090](0090-opencode-gets-an-installer-route-beside-the-removed-apm-target.md))
reaches it. Hermes has its own plugin command, which installs a folder of a
GitHub repository, and two kinds of plugin. A native one runs Python and can
add text to a new session's system prompt, but brings no MCP servers. A
portable one (`plugin.json`) brings skills and MCP servers, but no text.

### Who this affects

People who run Hermes in a repository with an `.okf/` bundle, and whoever
releases kmctl or changes `packages/kmctl/apm/`.

## Decision

`packages/kmctl/apm/` is also a native Hermes plugin. Hermes' own command
installs and updates it, and the skills are the files APM installs, so nothing
is copied and nothing can drift.

We rejected a portable plugin, because it cannot inject the briefing, and
kmctl puts knowledge in front of the agent rather than hoping it looks. It
would also start okf's server in the plugin's folder, where there is no
bundle. We rejected a separate installer like opencode's, because Hermes
already has one, and a second would be ours to maintain.

- `packages/kmctl/apm/plugin.yaml` and `__init__.py` **MUST** be the whole
  plugin, and the skills **MUST** load from `.apm/skills/`, not from a copy.
- The plugin **MUST** add a briefing only when the session's folder has an
  `.okf/` in it or above it, since Hermes also runs chats about other things.
  It **MUST** give kmctl the folder that holds `.okf/`, since
  `kmctl briefing` does not look in parent folders.
- With kmctl missing, failing or slow, it **MUST** add nothing and break
  nothing.
- It **MUST** run kmctl without `PYTHONPATH`, which Hermes points at its own
  packages; kmctl crashes on them.
- `scripts/release.py set` **MUST** write the version into `plugin.yaml`.

## Consequences

### What becomes easier

- One Hermes command installs the briefing and skills, and one updates them.
- A new skill in the APM package reaches Hermes with no extra step.

### What becomes harder

- The user adds the MCP servers by hand. Hermes runs them from one shared
  process, outside the session's folder, so okf's server needs one entry per
  repository.
- Hermes gets no knowledge rules and none of okf's agents.

### Risks we accept

- `hermes plugins install` takes the head of `main`, not a release, and the
  Hermes gateway updates plugins by itself. So a merge to `main` reaches
  Hermes users before a release, and the skills can be newer than the kmctl on
  PATH.
- APM users get two small files they do not use.
- `kmctl doctor` does not check Hermes; `hermes plugins list` does.

## Revisit when

- Hermes lets one plugin bring both prompt text and MCP servers.
- Hermes starts MCP servers in the session's folder.
- APM gains a Hermes target.

## Corrections

- 2027-01-01: `kmctl briefing` now looks in parent folders itself, up to the folder with `.git`. The plugin still gives it the folder that holds `.okf/`, because it names that folder to the agent and adds nothing where there is none.
