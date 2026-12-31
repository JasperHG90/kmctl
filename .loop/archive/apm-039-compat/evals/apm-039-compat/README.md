---
type: eval
title: 'Eval: apm-039-compat'
description: 'Definition of done for apm-039-compat: 14 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T12:59:49+00:00'
slug: apm-039-compat
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: a44da68a860d375cb607a50daaebe29aab6b4dc1a74644697b424f0ccbe809a6
  at: '2026-12-02T12:59:49+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: packages/kmctl/apm/claude/kmctl-briefing.sh prints kmctl briefing's output when kmctl works, and prints an install or upgrade hint naming this release when kmctl is missing or fails; it exits 0 in all three cases (I1).
  Fails when: the script exits nonzero in any case, prints no briefing when kmctl works, or prints no hint naming git+https://github.com/JasperHG90/kmctl@v<version>#subdirectory=packages/kmctl when kmctl is missing or fails
- r2: packages/kmctl/apm/antigravity/kmctl-briefing.sh prints kmctl briefing --format antigravity's JSON when kmctl works and {} when kmctl is missing or fails; it exits 0 in all three cases.
  Fails when: the script exits nonzero, or its stdout is not one JSON object, in any case
- r3: Each sub-package's .apm/hooks/hooks.json holds one SessionStart handler whose command is exactly sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh", with no shell grouping, substitution or chaining, and each file equals antigravity.package_hooks for its harness.
  Fails when: a hooks.json command differs, holds {, $(, backticks, ;, && or ||, or a file differs from package_hooks
- r4: kmctl doctor passes kmctl's hook in the form APM 0.39.3 deploys (a command running .../kmctl-briefing.sh), and fails, with a fix naming docs/how-to/upgrade-from-v1-0-to-v2-0.md, when an install still has the old inline hook or APM 0.33.0's root-relative okf Stop handler in .agents/hooks.json; a hooks file that is not a JSON object still fails.
  Fails when: the script form fails, the old inline hook or the 0.33.0 okf Stop handler passes, the fix does not name the switch page, a non-object hooks file passes, or a hook that is not kmctl's is counted
- r5: scripts/release.py set rewrites both install hints in packages/kmctl/apm/claude/kmctl-briefing.sh to the new version, and refuses naming the file when a hint is missing.
  Fails when: a hint keeps the old version, or a missing hint does not refuse
- r6: packages/kmctl/apm/apm.yml depends on okf's four skill folders, scaccogatto/okf-skills/skills/{okf,validate,backfill,visualize}, each at plugin.OKF_COMMIT, and not on the whole okf-skills repo, so APM deploys them as skills in every scope and never takes the Claude Code plugin path. Its .apm/agents/ ships bundle-weaver.md and event-analyzer.md, each byte-equal to okf's agents/ file at plugin.OKF_COMMIT.
  Fails when: a folder is missing, a ref differs from OKF_COMMIT, or the whole-repo scaccogatto/okf-skills entry remains, or an agent copy is missing or differs from okf's file at OKF_COMMIT
- r7: An apm install of kmctl's package with APM 0.39.3 for claude and antigravity deploys both SessionStart hooks and their scripts, okf's four skills under .claude/skills/ and .agents/skills/, okf's two agents under .claude/agents/, no .agents/plugins/, and the bundle and kmctl MCP servers; kmctl init and kmctl doctor then pass.
  Fails when: any of those pieces is missing, a .agents/plugins/ folder exists, or doctor reports a failure
- r8: kmctl, its tests, its install docs and the starter template run APM 0.39.3: APM_CLI is apm-cli==0.39.3, copier.yml's apm_version default is 0.39.3, and no apm-cli==0.33.0 pin is left (docs may still name 0.33.0 as the lowest release).
  Fails when: git grep finds apm-cli==0.33.0 in packages/kmctl/src, packages/kmctl/tests, packages/kmctl/README.md or docs, or copier.yml's apm_version default is not 0.39.3 (the v0.18-to-v1.0 guide, and the v1.0-to-v2.0 guide whose uninstall step runs APM 0.33.0, excepted)
- r9: kmctl update is gone: running it exits 2 as an unknown command, and plugin.tidy, antigravity.drop_apm_okf_stop and doctor's antigravity.apm-hooks check no longer exist.
  Fails when: kmctl update still runs, or any of tidy, drop_apm_okf_stop or the antigravity.apm-hooks check is still defined
- r10 (judgment): The docs give APM 0.33.0 or later as the lowest release (0.39.3 pinned), install as apm install then kmctl init, and one page, docs/how-to/upgrade-from-v1-0-to-v2-0.md, documents the one-time switch for both scopes: apm uninstall [-g] github.com/JasperHG90/kmctl/packages/kmctl/apm with APM 0.33.0, then bump the ref and apm install with 0.39.3, then kmctl init; it says why keeping or deleting the lockfile instead does not work, and to delete .agents/plugins/kmctl/ and the old plugin-patch OpenCode files by hand if present. They say the hook arrives as a script and okf's skills come from its four skill folders; the upgrade guide says okf's Stop check no longer runs in Claude Code for bundles that set upkeep: enforced.
  Fails when: a doc tells users to run kmctl update outside the switch page, describes the inline hook, pins 0.33.0 as the version kmctl runs, gives a switch other than uninstall-with-0.33.0-then-install, or the switch page misses a step
- r11: No live instruction tells anyone to run kmctl update: it is named only in the one-time switch page, the v0.18-to-v1.0 guide, release notes, .loop/ and accepted decision records.
  Fails when: git grep finds 'kmctl update' in packages/kmctl/src, packages/kmctl/apm, starter, .claude/rules, .okf/manifesto.md, .okf/summary.md or a docs/ page other than the switch page
- r12: When any of okf's four skills (okf, validate, backfill, visualize) or, for Claude Code, its two agents (bundle-weaver, event-analyzer) is missing from where the install puts them, at project or user scope, kmctl briefing prints one line naming the missing skills and the fix (apm install, then kmctl doctor) and still exits 0, and kmctl doctor fails with the same fix; with all four present neither says anything about okf.
  Fails when: a missing skill goes unreported by the briefing or doctor, the briefing exits nonzero, the fix line is absent, or a complete install gets an okf warning
- r13: Every okf skill kmctl's shipped skills and instructions name is one of the four skill folders kmctl's package installs (okf, validate, backfill, visualize), named without the okf: plugin prefix; the okf-bundle rule tells agents to run the validate skill with --strict.
  Fails when: a shipped skill or instruction names okf:validate or any okf: skill, or names an okf skill the package does not install
- r14: kmctl's package ships two skills, decision-gaps and write-docs: continue, handoff, audit, architecture-review, decision-log-review, practices-review and the kmctl-auditor agent are gone from the package and the wheel, and the v2.0 upgrade guide names each one.
  Fails when: the package's skills folder holds anything but decision-gaps and write-docs, kmctl-auditor or a dropped skill is in the package or the wheel, or the upgrade guide omits one of them
