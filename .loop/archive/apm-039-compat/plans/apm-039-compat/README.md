---
type: plan
title: 'Plan: apm-039-compat'
description: Make kmctl's APM package install its hooks, okf skills and MCP servers under APM 0.39.3.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T08:30:25+00:00'
slug: apm-039-compat
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# apm-039-compat

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

kmctl installs completely with APM 0.39.3, at project scope and user scope,
with okf-skills still a pinned dependency that `apm install` brings in.
Measured in scratch repos on 2026-12-02: a fresh install of kmctl v1.0.0 with
0.39.3 deploys 0 of 2 SessionStart hooks (Claude Code: "brace group";
Antigravity: "command substitution") and 0 of 4 okf skills to Claude Code,
because APM 0.39 treats okf-skills, which ships a Claude Code plugin manifest,
as a Claude Code plugin and parks it. With each hook a shipped script and okf
declared as its four skill folders, the install deployed 2 of 2 hooks and
4 of 4 okf skills in every scope, with no `apm approve`. The outcome:
`kmctl doctor` passes on a repo installed with APM 0.39.3, and the
integration tests run 0.39.3.

Moving an existing install is a one-time switch, the same in both scopes:
`apm uninstall [-g] github.com/JasperHG90/kmctl/packages/kmctl/apm` with
APM 0.33.0, the release that installed it, then `apm install` with 0.39.3
(spike 19). Keeping the lockfile fails, because 0.39.3 will not let okf's
skill folders overwrite files the old okf-skills package owned (spike 18),
and deleting it leaves 0.33.0's inline hook in Claude Code (spike 8).
`kmctl update`, whose tidy step only cleaned up after APM 0.33.0 and the
removed `plugin patch` verb, goes; install becomes `apm install`, then
`kmctl init`, which keeps files that exist.

## Problems

- P1: APM 0.39.3 refuses both SessionStart hooks in `packages/kmctl/apm/claude/.apm/hooks/hooks.json` and `packages/kmctl/apm/antigravity/.apm/hooks/hooks.json`, because their commands use shell grouping and substitution, so no install gets the session briefing.
- P2: APM 0.39.3 parks okf-skills as a Claude Code plugin, so Claude Code gets no okf skills; at user scope no setting deploys them as skills (APM's own plugin admission code says so), and the plugin route needs three approvals and does not load in worktrees or `claude -p`.
- P3: kmctl, its tests and the starter template pin APM 0.33.0 (`APM_CLI` in `packages/kmctl/src/kmctl/plugin.py`, `copier.yml`).
- P4: `kmctl update` exists only to run `kmctl init` again and clean up after APM 0.33.0 and the removed `plugin patch` verb; after the one-time switch it has nothing left to do.
- P5: An install that lacks okf's skills passes silently today: APM exits 0 when it parks a dependency, and doctor's `okf-skills` check compares the lock with disk, so it cannot see a package APM never deployed.
- P6: kmctl's shipped rules name okf's validate skill the plugin way, `Skill(okf:validate)`; installed as plain skills it is `validate`, so the rule points at a skill name that does not exist.
- P7: kmctl's package still ships six skills and an agent the operator no longer wants: `continue` and `handoff` (kmctl's MCP tools `new` and `handoffs` remain), and `audit`, its three review skills and the `kmctl-auditor` agent (the audit moved to kmaudit, ADR 0043).

## Goals

- G1: A user who installs kmctl with APM 0.39.3 gets the briefing hook, okf's skills and both MCP servers in every scope, and kmctl says so when any of them is missing.
- G2: kmctl's package ships only the skills the operator keeps: `decision-gaps` and `write-docs`.

## Outcomes

### O1: Each harness's SessionStart hook is a shipped script that APM deploys
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `new:packages/kmctl/apm/claude/kmctl-briefing.sh`, `new:packages/kmctl/apm/antigravity/kmctl-briefing.sh`, `packages/kmctl/apm/claude/.apm/hooks/hooks.json`, `packages/kmctl/apm/antigravity/.apm/hooks/hooks.json`, `packages/kmctl/src/kmctl/plugin.py`, `packages/kmctl/src/kmctl/antigravity.py`, `packages/kmctl/src/kmctl/doctor.py`, `scripts/release.py`, `new:packages/kmctl/tests/test_hook_scripts.py`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_antigravity.py`, `packages/kmctl/tests/test_doctor.py`, `packages/kmctl/tests/test_repo_name.py`, `packages/kmctl/tests/test_plugin.py`, `packages/kmctl/tests/test_init.py`, `packages/kmctl/tests/test_docs.py`, `tests/scripts/test_release.py`
- checked by: `uv run pytest` green with the existing hook tests moved to the script form, and tests that run each script with kmctl missing, failing and working (exit 0 every time; Antigravity's stdout is JSON), and that doctor passes the deployed script hook and recognises the old inline form so it can flag it
- seen by: operator

### O2: kmctl's package depends on okf's four skill folders and ships pinned copies of okf's two agents, not the okf-skills plugin
- kind: behaviour
- goal: G1
- fixes: P2
- needs: none
- touches: `packages/kmctl/apm/apm.yml`, `new:packages/kmctl/apm/.apm/agents/bundle-weaver.md`, `new:packages/kmctl/apm/.apm/agents/event-analyzer.md`, `packages/kmctl/src/kmctl/plugin.py`, `packages/kmctl/src/kmctl/doctor.py`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_doctor.py`, `tests/test_repo_apm.py`
- checked by: a test that the package lists `scaccogatto/okf-skills/skills/{okf,validate,backfill,visualize}` each at `plugin.OKF_COMMIT` and not the whole repo; a test that each agent copy is byte-equal to okf's `agents/` file at `plugin.OKF_COMMIT`; the integration test finding okf's four skills under `.claude/skills/` and `.agents/skills/`, both agents under `.claude/agents/`, and no `.agents/plugins/`
- seen by: operator

### O3: kmctl, its tests and the starter template run APM 0.39.3
- kind: support
- goal: G1
- fixes: P3
- needs: O1, O2
- touches: `packages/kmctl/src/kmctl/plugin.py`, `packages/kmctl/tests/helpers.py`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_antigravity.py`, `packages/kmctl/tests/test_doctor.py`, `packages/kmctl/tests/test_plugin.py`, `copier.yml`, `packages/kmctl/tests/test_starter.py`
- checked by: `uv run pytest -m integration` against APM 0.39.3
- seen by: operator

### O4: The docs and the knowledge describe the install under APM 0.39.3
- kind: support
- goal: G1
- fixes: P3
- needs: O3
- touches: `docs/how-to/install-kmctl-with-apm.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/reference/commands.md`, `docs/how-to/start-a-repository-with-kmctl-starter.md`, `packages/kmctl/README.md`, `.okf/architecture/overview.md`, `.okf/decisions/0014-apm-is-the-only-install-route.md`, `.okf/decisions/0021-apm-installs-kmctl-s-package-kmctl-plugin-patch-adds-the-rest.md`, `.okf/decisions/0015-antigravity-gets-skills-and-rules-from-apm-and-a-kmctl-plugin-folder.md`
- checked by: `kmctl check`, and a review that no doc still describes the inline hook or pins 0.33.0; the three ADRs get dated Corrections lines, not rewrites
- seen by: operator

### O5: `kmctl update` is removed, and the one-time switch is documented
- kind: behaviour
- goal: G1
- fixes: P4
- needs: O2
- touches: `new:docs/how-to/upgrade-from-v1-0-to-v2-0.md`, `new:.okf/decisions/0079-kmctl-installs-with-apm-install-then-kmctl-init.md`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/src/kmctl/plugin.py`, `packages/kmctl/src/kmctl/antigravity.py`, `packages/kmctl/src/kmctl/doctor.py`, `packages/kmctl/src/kmctl/briefing.py`, `starter/justfile.jinja`, `starter/README.md.jinja`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/cli-version-floor.md`, `.okf/manifesto.md`, `docs/start-here.md`, `docs/tutorials/get-started-with-kmctl.md`, `docs/explanation/why-one-hook-and-report-only-audits.md`, `packages/kmctl/tests/test_cli.py`, `packages/kmctl/tests/test_briefing.py`, `packages/kmctl/tests/test_network_retry.py`, `tests/scripts/test_release_docs.py`, `.claude/rules/okf-bundle.md`, `.okf/summary.md`, `packages/kmctl/tests/helpers.py`
- checked by: `kmctl update` exits 2 as an unknown command; `drop_apm_okf_stop` and `tidy` are gone; doctor fails, with a fix naming `docs/how-to/upgrade-from-v1-0-to-v2-0.md`, when an install still has the old inline hook or APM 0.33.0's root-relative okf Stop handler (it replaces `antigravity.apm-hooks`, and keeps reporting a hooks file that is not a JSON object); doctor's fixes name `kmctl init` or the switch page, never `kmctl update`; the switch page gives the two-step switch (uninstall with APM 0.33.0, install with 0.39.3) for both scopes, and says okf's Stop check no longer runs in Claude Code for bundles that set `upkeep: enforced` (kmctl ships no Stop hook, invariant I1, ADR 0075); a draft decision record superseding the install step in ADR 0075
- seen by: operator

### O6: The session briefing and doctor say when okf's skills are missing
- kind: behaviour
- goal: G1
- fixes: P5
- needs: O2
- touches: `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/src/kmctl/doctor.py`, `packages/kmctl/src/kmctl/plugin.py`, `packages/kmctl/tests/test_briefing.py`, `packages/kmctl/tests/test_doctor.py`
- checked by: tests where okf's four skills are present, partly missing and absent, at project and user scope: the briefing prints one line naming the missing skills and the fix (`apm install`, then `kmctl doctor`) and still exits 0 (I1), and doctor fails with the same fix
- seen by: operator

### O7: kmctl names okf's skills by the names they install under
- kind: behaviour
- goal: G1
- fixes: P6
- needs: O2
- touches: `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `.claude/rules/okf-bundle.md`, `packages/kmctl/tests/test_apm_package.py`
- checked by: a test that every okf skill name kmctl's shipped skills and instructions mention (as `okf:NAME` or as a skill) is one of the four folder names kmctl's package installs, and that none uses the `okf:` plugin prefix
- seen by: operator

### O8: kmctl's package ships only decision-gaps and write-docs
- kind: behaviour
- goal: G2
- fixes: P7
- needs: none
- touches: `packages/kmctl/apm/.apm/skills/`, `packages/kmctl/apm/.apm/agents/`, `scripts/smoke_wheel.py`, `tests/test_audit.py`, `tests/test_skills.py`, `tests/scripts/test_smoke_wheel.py`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_doctor.py`, `packages/kmctl/tests/test_docs_frontmatter.py`, `docs/how-to/upgrade-from-v1-0-to-v2-0.md`
- checked by: tests that the package's skills folder holds exactly `decision-gaps` and `write-docs`, that the six skills and `kmctl-auditor` are gone from the package and the wheel, and that the upgrade guide names them
- seen by: operator

## Could invalidate this plan

- R1: APM 0.39.3 may refuse or misplace a hook that runs a shipped script for one harness or scope (project, `-g`), which would leave no hook shape that both survives a missing kmctl (manifesto I1) and installs. Settled by spike:apm-039-compat/5: a script at the sub-package root, run as `sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"`, deployed for Claude Code in project and `-g` scope and for Antigravity, and each copy exited 0 without kmctl (Antigravity's printing `{}`). APM copies it to `.claude/hooks/claude/` and `.agents/hooks/antigravity/`.
- R2: No okf declaration may deploy okf's skills in both scopes under APM 0.39.3. Settled by spike:apm-039-compat/16: okf's four skill folders as pinned dependencies deployed all four skills at project scope (both harnesses) and at `-g`, with no plugin, nothing parked and no approval. Whole-repo declarations fail one scope each: `skills: ["*"]` parks at user scope (spike:apm-039-compat/11), and the plugin route needs three approvals and is unconfirmed in Claude Code (spike:apm-039-compat/14).
- R3: APM 0.39.3 may refuse the local git server the integration tests install from (`packages/kmctl/tests/fixtures/githttp.py`), which would leave O3 with no way to test an install. Settled by spike:apm-039-compat/3: 0.39.3 installed a subfolder package at a tag from the fixture with `--allow-insecure`, unchanged; only the `apm-cli` pin in `packages/kmctl/tests/helpers.py` moves.
- R7: okf's backfill skill launches two agents, `bundle-weaver` and `event-analyzer`, which the skill folders do not bring. Settled by spike:apm-039-compat/20: APM refuses them as single-file dependencies (the name must end in `.agent.md`) and refuses okf's `agents/` folder as a package, so no pinned dependency can bring them until okf renames them; the operator chose pinned copies in kmctl's package, checked byte-equal to okf at the pinned commit, and an upstream request to rename them.
- R4: The okf change may raise the lowest APM release kmctl works with. Settled by spike:apm-039-compat/17: APM 0.33.0 installs the four skill folders too, so 0.33.0 stays the floor; kmctl pins 0.39.3.
- R5: In user scope with `CLAUDE_CONFIG_DIR` set somewhere other than `$HOME/.claude`, `apm install -g` may write a hook command whose script path does not exist. Settled by spike:apm-039-compat/6: APM wrote settings and the script under `CLAUDE_CONFIG_DIR`, and the hook command's absolute path reached the script and exited 0.
- R6: The one-time switch may leave 0.33.0's inline hook beside the new one, or fail outright, so doctor fails and the briefing runs twice. Settled by spike:apm-039-compat/19: `apm uninstall` with APM 0.33.0, then `apm install` with 0.39.3, left one script hook per harness and okf's four skills at project scope and at `-g`, with no old okf Stop entry. Spike 18 showed that keeping the lockfile fails and spike 8 that deleting it leaves the old hook, so the switch page gives only the two-step switch.
