---
type: decision
title: "ADR 0020: APM installs the hooks, MCP server and rules; kmctl patches the rest"
description: "kmctl's APM package ships its SessionStart hooks, okf's MCP server and per-harness rules in sub-packages; kmctl writes only what APM cannot install yet: Antigravity agents and the fix for okf's Antigravity Stop hook."
tags: [adr, decision, install, apm, antigravity]
generated:
  by: process:kmctl/0.3.0
  at: 2026-10-17T14:20:56Z
status: stable
sources:
  - resource: "packages/kmctl/apm/apm.yml"
  - resource: "packages/kmctl/apm/claude/apm.yml"
  - resource: "packages/kmctl/apm/antigravity/apm.yml"
  - resource: "packages/kmctl/src/kmctl/plugin.py"
  - resource: "packages/kmctl/src/kmctl/antigravity.py"
  - resource: "scripts/sync_antigravity_rules.py"
verified:
  - by: human:jasper
    at: 2026-11-27T09:48:51Z
  - by: human:jasper
    at: 2026-11-27T20:41:20Z
---

# ADR 0020: APM installs the hooks, MCP server and rules; kmctl patches the rest

## Context

Since [ADR 0014](0014-apm-is-the-only-install-route.md) kmctl wrote some of
its install itself: the Claude Code SessionStart hook and okf's MCP server,
and for Antigravity a plugin folder holding the agents, the rules
([ADR 0016](0016-antigravity-rules-come-from-the-kmctl-plugin-folder.md)),
the hooks and the MCP server
([ADR 0015](0015-antigravity-gets-skills-and-rules-from-apm-and-a-kmctl-plugin-folder.md),
[ADR 0018](0018-kmctl-runs-okf-s-stop-check-for-antigravity.md)). Each came
from a narrow spike that APM did not do it, not from APM's documentation as
a whole. The operator asked (2026-10-17) to hand back to APM everything APM
can do and to document what it cannot.

A review of apm-cli 0.33.0's source (the newest release) and the ticket's
spikes found:

- A package can ship hooks (`.apm/hooks/hooks.json`); APM merges them into
  `.claude/settings.json` and `.agents/hooks.json`, records what it wrote in
  `apm-hooks.json`, and keeps every command byte for byte
  (spike:apm-hands-back/3).
- A package can declare an MCP server under `dependencies.mcp`. APM trusts a
  direct dependency's server and writes it to `.mcp.json`,
  `.agents/mcp_config.json` and, with `-g`, the user `.claude.json`; it skips
  a transitive one, which is why kmctl's package declares okf's server
  itself (spike:apm-hands-back/1, /5).
- A package can depend on sub-packages by relative path, each with its own
  `targets:`, so each harness gets only its own rules and hooks
  (spike:apm-hands-back/1). APM resolves every sub-package whatever the
  target, so each needs an `.apm/` folder (spike:apm-hands-back/4).
- agy loads a SessionStart hook from the workspace `.agents/hooks.json` under
  APM's hook name `apm`, and okf's server from `.agents/mcp_config.json`
  (spike:apm-hands-back/2).
- APM writes an Antigravity rule's several globs as a YAML list, which agy
  refuses; written in `applyTo` as `**/` globs joined by escaped commas
  (`\,`), they come out as the one string agy reads
  (spike:apm-hands-back/1). The `\,` escape is meant for a comma inside one
  glob, so this leans on APM's parser.

## Decision

kmctl's package is three APM packages in `apm/`:

- `apm/` (shared): the skills, kmctl-auditor, the okf-skills dependency,
  okf's MCP server `okf-bundle` under `dependencies.mcp` (kmctl's `sh`
  launcher at the pinned okf commit), and `./claude` and `./antigravity`.
- `apm/claude/` (`targets: [claude]`): the four rules, and the SessionStart
  hook running `kmctl briefing`.
- `apm/antigravity/` (`targets: [antigravity]`): the four rules, generated
  from the Claude copies by `scripts/sync_antigravity_rules.py` (a test fails
  when a copy is stale; each copy opens with an HTML comment naming its
  source, the script and this decision); the SessionStart hook running
  `kmctl briefing --format antigravity`; and ADR 0018's okf Stop wrapper,
  now running from `.agents/`.

`kmctl plugin install` writes none of these. It removes, before running APM,
what an older kmctl wrote that APM now writes, at project and user scope: a
kmctl SessionStart group APM's `apm-hooks.json` does not record, and an
`okf-bundle` entry that differs from the package's. `kmctl doctor` checks the
files APM writes.

What APM cannot do yet, and what kmctl does meanwhile:

| Gap | Stopgap | Drop it when |
|---|---|---|
| APM writes no agents for Antigravity (APM issue #2990, accepted, unreleased; it will not translate tool names either). | kmctl writes `.agents/plugins/kmctl/` with `plugin.json` and the agents translated from Claude Code's format. | APM ships agents for Antigravity and kmctl's package can ship an Antigravity-format agent file in `apm/antigravity/`. |
| APM writes okf's Antigravity Stop hook as `bash ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"`, a path from the repository root, but agy runs hooks in `.agents/`; okf also prints Claude Code's `"block"`. No APM issue is filed. | kmctl takes that handler out of `.agents/hooks.json`; the package's wrapper runs okf's check instead (ADR 0018). | APM writes Antigravity hook paths relative to `.agents/`, or okf ships target-specific hook files with agy's output. |
| `apm uninstall -g` leaves `okf-bundle` in the user `.claude.json` (spike:apm-hands-back/5); at project scope uninstall removes it. | None; the install how-to gives `claude mcp remove okf-bundle --scope user`. | APM removes a user-scope MCP server on uninstall. |
| A consumer whose `apm.yml` limits executables (an `executables:` block, or the deprecated `allowExecutables:`) gets no hook or MCP server from a package it has not approved. | None; the docs say to run `apm approve --pending` and approve kmctl's package. | Not an APM bug: the consumer's choice. |
| A user with their own okf server under another name now gets `okf-bundle` as well; kmctl used to add none then. | None; the README warns to uninstall the okf plugin (`okf@scaccogatto`), and doctor passes either way. | APM can skip a server another entry already provides. |

Rejected:

- Keeping kmctl's own writers. Two owners of the same hook and server meant
  two copies of each after an `apm install`, and state APM did not record.
- One Antigravity rule file per glob, which works without the escape. It
  turns four rules into a dozen files and splits each rule's guidance.

## Consequences

- `apm install` (or `apm update`) alone keeps the hook, rules and MCP
  server current; `apm uninstall` removes them.
- kmctl's remaining install-time work is the two stopgaps above; the next
  ticket moves it to `kmctl plugin patch`.
- ADR 0016 is superseded: the rules come from APM again, in the form agy
  reads. ADRs 0014, 0015 and 0018 point here for what changed.

Supersedes [ADR 0016](0016-antigravity-rules-come-from-the-kmctl-plugin-folder.md).

## Correction, 2026-10-17

The Decision says `kmctl plugin install` removes, before running APM, what
an older kmctl wrote that APM now writes. That verb is gone ([ADR 0021](0021-apm-installs-kmctl-s-package-kmctl-plugin-patch-adds-the-rest.md)):
`kmctl plugin patch` does the removing, after the user's `apm install`, and
it never runs APM; when APM must write a piece again, it says to run
`apm install` again (`src/kmctl/plugin.py`).

## Correction, 2026-10-19

The Decision says each Antigravity rule copy opens with an HTML comment
naming its source, the script and this decision. The comment is gone:
`scripts/sync_antigravity_rules.py` writes each copy as its front matter
and the Claude body only. APM installs these copies into other
repositories, where a note telling a maintainer to edit kmctl's source and
run a kmctl script means nothing. What keeps the copies generated is what
already guarded them: the pre-commit hook that runs the script on any edit,
the stale-copy test in `tests/test_apm_package.py`, and the script's
docstring.

## Correction, 2026-10-19

The Decision declares okf's MCP server as `okf-bundle` and has an install
remove an `okf-bundle` entry an older kmctl wrote that differs from the
package's. The package now declares it as `bundle`, okf's own name for it,
so `apm audit --ci` passes its `config-consistency` check (issue #28,
spike:antigravity-apm-audit/4). Where the table says `okf-bundle`, read
`bundle`; the user-scope remove is `claude mcp remove bundle --scope user`.
`kmctl plugin patch` no longer removes a server: under the name `bundle`
that step, `drop_old_mcp`, would delete the server okf writes under the
same name, and only an older kmctl wrote the entry it was for. kmctl has no
users on those versions. `kmctl doctor`'s Claude Code check passes a
`bundle` that runs okf's script, kmctl's launcher or not; its Antigravity
and OpenCode checks still want kmctl's launcher (`src/kmctl/doctor.py`).

## Correction, 2026-11-16

The Decision puts kmctl's three APM packages in `apm/`, `apm/claude/` and
`apm/antigravity/`. Since
[ADR 0045](0045-each-package-keeps-its-apm-package-and-version.md) they
live in `packages/kmctl/apm/`, `packages/kmctl/apm/claude/` and
`packages/kmctl/apm/antigravity/`, with the shared package's `apm.yml` at
`packages/kmctl/apm/apm.yml`. What each one holds is unchanged. Releases up
to v0.12.2 still have them in `apm/`.

## Corrections

- 2026-11-30: the Antigravity agents and Stop wrapper kmctl writes is superseded by [ADR 0075](0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md).
- 2026-12-01: kmctl plugin patch is gone; kmctl update, run after apm install, does the removing ([ADR 0075](0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md)).
- 2026-12-02: kmctl 2.0's shared package holds decision-gaps, write-docs and okf's two agents, not kmctl-auditor, and depends on okf's four skill folders ([ADR 0079](0079-kmctl-installs-with-apm-install-then-kmctl-init.md)).
- 2026-12-03: the 1.0.0 to 2.2.0 releases were withdrawn and 2.2.0 re-released as v1.0.0, so the shared package that holds `decision-gaps`, `write-docs` and okf's two agents, and depends on okf's four skill folders, is v1.0.0's. `kmctl update` is gone: an install is `apm install`, then `kmctl init`, and kmctl removes nothing of an install (ADR 0079).
- 2027-01-01: doctor has no OpenCode MCP check. Its one opencode check, `opencode.install`, reads the installer's payload and link, and opencode's plugin declares the `bundle` launcher itself ([ADR 0090](0090-opencode-gets-an-installer-route-beside-the-removed-apm-target.md)).
