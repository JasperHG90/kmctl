---
type: verdict
title: 'Verdict: apm-039-compat reviewer round 1'
description: 'reviewer verdict for round 1 of apm-039-compat: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T13:09:04+00:00'
slug: apm-039-compat
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The core change is sound. Both hooks are shipped scripts that exit 0 in
every case (I1 holds, and there is no Stop hook). okf comes as four pinned
skill folders plus byte-checked agent copies. `kmctl update`, `tidy` and
`drop_apm_okf_stop` are gone. Doctor and the briefing report missing okf
pieces and an install that was never switched. The accepted ADRs got only
dated Corrections lines. Every gate and row passes. One blocking defect:
the upgrade guide's path for starter projects leaves them on APM 0.33.0
and stops on a merge conflict, which I reproduced. That is the path most
starter users will follow. Three small doc and test-strength fixes ride
along.

## Checked

- Gates, re-run by me with `loopctl gate stamp` in the worktree: lint,
  format, tests (2072 passed), integration (18 passed), and rows r1 to r9
  and r11 to r14 all pass. Result: `stamp green: 2ff53776d22fcf52314750a4870247f3901d946b8cfa04d67017367cbebdc6b9`.
  `kmctl check` reports "all checks passed".
- I1: read both `kmctl-briefing.sh` scripts and both hooks.json files.
  Each script guards `command -v kmctl`, falls back on failure and ends in
  `exit 0`. Antigravity's prints `{}` or the JSON. Each hooks.json has one
  SessionStart handler and no Stop handler. The hook scripts run with
  `sh`, so the file mode does not matter. In r7, APM 0.39.3 deploys the
  hook as `${CLAUDE_PROJECT_DIR}/.claude/hooks/claude/...` and
  `./hooks/antigravity/...`, and doctor's `is_script_hook` accepts both.
- r1/r2: test_hook_scripts runs the deployed command with
  CLAUDE_PLUGIN_ROOT set and a fake kmctl that is missing, failing or
  working. It asserts exit 0, the hint naming `plugin.HOOK_INSTALL`, and
  JSON stdout. This matches the fails_when.
- r3: the hooks.json files equal `package_hooks`, and the commands hold
  no shell grouping, substitution or chaining. r5: release.py now rewrites
  the script.
- r4: the BREAKS table covers the inline hook (both harnesses), two
  script hooks, okf installed as one package, and the 0.33.0 okf Stop
  handler, each with SWITCH_FIX. A hooks file that is not a JSON object
  is covered in test_antigravity and test_doctor.
- r6: apm.yml lists the four folders at OKF_COMMIT. The agent copies are
  checked against pinned sha256 values, and an integration test checks
  those values against okf's raw files. The okf issue link resolves:
  scaccogatto/okf-skills now redirects to ekar-is/okf-skills, issue 77,
  which is open.
- r12: read `plugin.okf_missing` and the briefing and doctor tests. The
  project, user and CLAUDE_CONFIG_DIR scopes are covered for the
  briefing, and the briefing exits 0. Doctor fails through `_okf_skills`
  and `_claude_agents`.
- r13: the regex scan finds no `okf:` in the shipped skills or
  instructions. The copied okf agent bundle-weaver.md says
  `okf:event-analyzer`, but it must stay byte-equal to okf's file, so I
  did not raise it.
- r8/r11: confirmed with git grep. A wider grep of live docs, the
  README, starter, rules, manifesto, summary and architecture for removed
  skills, the auditor and `okf:` found only f2 and f3.
- r10 (judgment): read the switch page and the install docs. The switch
  page has uninstall with 0.33.0 for both scopes, re-adding the entry,
  install with 0.39.3, then `kmctl init`. It explains why keeping or
  deleting the lockfile fails, lists the hand deletions, and covers the
  Stop check. No doc describes the inline hook or pins 0.33.0. The starter
  subsection is wrong (f1).
- f1 reproduction: I made a two-tag copier template in the scratchpad
  (v1: apm_version 0.33.0 and the kmctl entry at v1.0.0; v2: 0.39.3 and
  v2.0.0). I rendered v1, removed the entry as `apm uninstall` does,
  committed, then ran `copier update --defaults --trust --data
  kmctl_ref=v2.0.0` (copier 9.19.1). Result: `.copier-answers.yml` keeps
  `apm_version: 0.33.0`, the justfile keeps 0.33.0, and apm.yml is `UU`
  with conflict markers around the new entry.
- ADRs: `git diff --numstat` shows only added lines in 0005, 0008, 0009,
  0014, 0015, 0020, 0021, 0036, 0037, 0046, 0060 and 0075, each under a
  dated `## Corrections`. ADR 0079 is a draft with Context, Decision and
  Consequences.
- Read in full: the diffs of plugin.py, doctor.py, antigravity.py,
  briefing.py, `__init__.py`, release.py, smoke_wheel.py, the starter
  justfile and README, copier.yml, release.yml, manifesto, summary, the
  explanation, start-here and tutorial docs, and hide.py.

## Findings

- f1 (bug, blocking): the starter subsection of
  `docs/how-to/upgrade-from-v1-0-to-v2-0.md` says `just upgrade v2.0.0`
  moves `apm_version` to 0.39.3 and puts kmctl's entry back in apm.yml.
  Neither happens. `copier update --defaults` reuses the earlier answers,
  so `apm_version` stays 0.33.0 (this hits every existing starter
  project, so `just install` keeps running APM 0.33.0 after any upgrade).
  The removed entry conflicts instead of returning, and `_merged` then
  stops the recipe. Fix the recipe, for example by passing
  `--data apm_version=0.39.3`, or fix the guide so the user sets it. Also
  say how to resolve the apm.yml conflict, or drop the entry removal for
  starter projects if the uninstall leaves it. Then test the starter path.
- f2 (docs): `.claude/rules/okf-bundle.md:29` still names `/handoff`. Say
  kmctl's `new` tool, as the packaged rule does.
- f3 (docs): drop "the audit agent" from plugin.py's module docstring.
- f4 (test-strength): make r9's test (or a test r9's `-k` selects) assert
  that `plugin.tidy`, `antigravity.drop_apm_okf_stop` and an
  `antigravity.apm-hooks` check id are absent. Extend the wheel exclusion
  in `test_wheel_reports_the_set_version_and_carries_the_skills` to every
  dropped skill. In the r7 test, run `kmctl init` and assert that no
  doctor check fails, or narrow r7's behavior text.

## Notes

- The manifesto's I3 now calls the 500-token budget a guideline that the
  missing-okf line may break on a broken install. That waters down an
  invariant without a decision record. It is defensible because the line
  appears only on a broken install, but the operator should know.
- commands.md says that at user scope `claude.okf-agents` looks in
  `$CLAUDE_CONFIG_DIR/agents/`. `_claude_agents` looks under
  `apm_root(user)/.claude/agents`, which is `~/.claude`. The two only
  agree when CLAUDE_CONFIG_DIR is unset. Doctor's other user-scope file
  checks make the same assumption, and that assumption predates this
  change.
- The install docs now ask for "APM 0.39.3", where row r10 expects them
  to give 0.33.0 or later as the lowest release. Asking for the pinned
  release is the safer statement, so I did not raise it.
