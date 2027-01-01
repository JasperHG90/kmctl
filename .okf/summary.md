---
type: summary
title: "Summary: kmctl"
description: "The whole of kmctl in at most 500 words: what it is for, how its parts fit, what its records settle and where it stands, citing the concepts; start here."
generated:
  by: claude-opus/5.5
  at: 2026-10-18
tags: [summary]
verified:
  - by: human:jasper
    at: 2026-11-29T10:15:20Z
---

# Summary: kmctl

## The project

kmctl keeps a repository's knowledge current: `docs/` for people who use a
project, an `.okf/` bundle for people and agents working on it. Since
nothing can force knowledge to stay true, kmctl puts it in front of the
agent at session start and audits it; a person decides
([manifesto](manifesto.md)). It serves maintainers and their agents in
Claude Code and Antigravity, and in opencode and Hermes
([ADR 0090](decisions/0090-opencode-gets-an-installer-route-beside-the-removed-apm-target.md),
[ADR 0091](decisions/0091-hermes-installs-kmctl-s-apm-package-folder-as-a-native-plugin.md)).

## How it works

Four parts ([overview](architecture/overview.md)). kmctl in `packages/kmctl/src/kmctl/`
alone writes knowledge; agents use its MCP server
([ADR 0075](decisions/0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md)).
An APM package in `packages/kmctl/apm/` carries two skills, okf's
skills and agents, four rules and hook scripts; APM installs it, and
projects commit all but
`apm_modules/` ([ADR 0030](decisions/0030-projects-commit-what-apm-deploys.md)).
A GitHub Action runs free checks per pull request and an opt-in LLM
[reread](decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md).
A copier template starts projects pinned to a release.

An agent reads in layers: the SessionStart hook injects `kmctl briefing`,
the `CLAUDE.md` and `AGENTS.md` block points here, this page
to the indexes, the indexes to the concepts. This page is best-effort:
the agent updates it when a change makes it wrong; nothing checks
([ADR 0069](decisions/0069-the-summary-is-best-effort-with-no-ack-and-no-freshness-check.md)). Each
project pins kmctl in `apm.lock.yaml`; the `kmctl` on PATH hands every
command to that release
([ADR 0026](decisions/0026-the-kmctl-on-path-runs-the-release-a-project-s-lock-pins.md)).

## What it has settled

- **Prompts may, code must.** Verbs write the numbering, front matter,
  index entries and `docs/` folder indexes; the agent writes the prose, and
  skills only route to verbs
  ([ADR 0001](decisions/0001-standalone-cli-installs-its-plugin.md),
  [ADR 0022](decisions/0022-docs-pages-carry-optional-okf-front-matter-and-generated-folder-indexes.md),
  [ADR 0066](decisions/0066-kmctl-writes-nothing-to-the-log.md)).
- **Inject, don't link.** An agent reads a page only if it
  knows to look, so knowledge arrives through a hook that never blocks,
  plus rules where the briefing alone left too few records written
  ([ADR 0002](decisions/0002-briefing-and-rules-injected-by-the-cli.md),
  [ADR 0070](decisions/0070-review-due-runs-on-demand-not-in-the-briefing-or-ci.md),
  [ADR 0011](decisions/0011-kmctl-init-writes-knowledge-rules-and-a-claude-md-block-for-claude-code.md)).
  Antigravity also relays okf's Stop check
  ([ADR 0018](decisions/0018-kmctl-runs-okf-s-stop-check-for-antigravity.md)).
  A change a user sees carries its `docs/` page, and check warns when
  `docs/` never started
  ([ADR 0086](decisions/0086-a-change-to-what-a-user-sees-carries-its-docs-page-in-the-same-change.md),
  [ADR 0087](decisions/0087-check-warns-never-fails-on-a-grown-bundle-with-no-user-docs.md)).
- **OKF as it is.** kmctl uses the spec's fields, so any bundle works;
  staleness comes from
  `stale_after`, `sources` and each page's last commit, with no `covers`
  field, and is listed only on request
  ([ADR 0067](decisions/0067-review-due-compares-each-page-with-its-own-last-commit.md)).
- **Judging is not trusting.** Audits report and never write; only a person
  accepts a decision, and the record names them. The CI
  audit takes any provider and never runs beside a GitHub token
  ([ADR 0005](decisions/0005-audits-report-only.md),
  [ADR 0017](decisions/0017-the-ci-audit-is-a-standalone-pydanticai-agent-script.md),
  [ADR 0068](decisions/0068-accepting-a-draft-decision-names-the-person.md)).
- **One version, one owner per file.** The package matches the CLI's
  version. APM owns what it installs; kmctl patches only its gaps, each
  until APM closes it
  ([ADR 0014](decisions/0014-apm-is-the-only-install-route.md),
  [ADR 0020](decisions/0020-apm-installs-the-hooks-mcp-server-and-rules-kmctl-patches-the-rest.md),
  [ADR 0021](decisions/0021-apm-installs-kmctl-s-package-kmctl-plugin-patch-adds-the-rest.md)).
  CI makes releases, and each tag releases the template too
  ([ADR 0012](decisions/0012-releases-come-from-ci.md),
  [ADR 0025](decisions/0025-the-starter-template-lives-in-kmctl-and-shares-its-release-tags.md)).

The [decision index](decisions/index.md) lists every record.

## Where it stands

All four parts work, for three harnesses. I1, I3 and I4 are enforced by
tests; I2 is `planned`. The audit is kmaudit, its own package
([ADR 0043](decisions/0043-the-audit-is-its-own-library-kmaudit-served-over-mcp.md)):
agents write checks it reruns with no model
([the audit pipeline](architecture/audit-pipeline.md)).
kmctl works from code to knowledge, kmaudit back
([ADR 0046](decisions/0046-kmctl-works-from-code-toward-knowledge-and-kmaudit-from-knowledge-toward-code.md)).
