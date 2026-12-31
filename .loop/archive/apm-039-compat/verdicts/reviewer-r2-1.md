---
type: verdict
title: 'Verdict: apm-039-compat reviewer round 2'
description: 'reviewer verdict for round 2 of apm-039-compat: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T13:37:22+00:00'
slug: apm-039-compat
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

All four round-1 findings are fixed and the fixes break nothing I could find. The gate stamp is green for this tree.

## Checked

- Gates: ran `loopctl gate stamp` from the worktree myself; every row passed, `stamp green: d45a7f01393d708771016ecfff9e6623c355be52d0f025a71670782ce075e9be`, the round's fingerprint.
- f1: read `copier.yml` (apm_version is `when: false` with default 0.39.3), `starter/justfile.jinja` (still renders `{{ apm_version }}`, which takes the default), and the new test `test_upgrade_moves_apm_version_past_a_stored_answer`. The test stores 0.33.0 in the answers file and the justfile, runs `copier update --defaults` with a new kmctl_ref, and asserts no unmerged files, the template's APM in the justfile, and no apm_version in the answers. It would fail if the stored answer still won. I ran the starter tests (`-k "apm_version or upgrade"`, 6 passed). The guide's starter section now restores apm.yml with `git checkout -- apm.yml` before the commit, so copier sees an unchanged apm.yml and does not conflict. The starter has no apm.lock.yaml, so committing the lock changes from step 2 cannot conflict. The starter how-to's apm_version row matches the new behaviour. No other place refers to the stored answer.
- f2: `.claude/rules/okf-bundle.md:28-30` now says handoffs are written with kmctl's `new` tool, kind `handoff`, which matches the packaged instruction copies. No `/handoff` is left in `.claude/rules` or `packages/kmctl/apm`.
- f3: the plugin.py module docstring lists okf's agents and no audit agent.
- f4: r9's test asserts `plugin.tidy` and `antigravity.drop_apm_okf_stop` are gone and doctor's source has no `antigravity.apm-hooks`. r14's wheel test builds `dropped` from `REMOVED` (the three review skills, audit, continue, handoff, kmctl-auditor) and asserts the wheel holds none of them. r7's consumer test goes through `apm_install`, which runs kmctl init, asserts `init.okf` and `init.docs` pass, and asserts no doctor check fails. `docs/reference/commands.md:477` names `~/.claude/agents/` at user scope.

## Findings

f1 resolved: copier.yml makes apm_version unstored, a test covers the stored-answer case, and the guide restores apm.yml before `just upgrade`.
f2 resolved: the repository's okf-bundle rule names kmctl's `new` tool.
f3 resolved: the docstring no longer names the audit agent.
f4 resolved: the r7, r9 and r14 tests now assert their fails_when.

## Notes

`test_update_removed_with_its_cleanup_helpers_and_old_check` ends with `'"antigravity.okf-stop"' in source or "okf-stop" in source`; the second clause makes the first redundant. It is harmless and outside the row's fails_when.
