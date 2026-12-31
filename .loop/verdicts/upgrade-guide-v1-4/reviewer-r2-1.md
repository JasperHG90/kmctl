---
type: verdict
title: 'Verdict: upgrade-guide-v1-4 reviewer round 2'
description: 'reviewer verdict for round 2 of upgrade-guide-v1-4: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-07T13:29:44+00:00'
slug: upgrade-guide-v1-4
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

Both findings sent back are fixed. The guide now limits the "still passes" claim to plain `kmctl check` and the CI action, and names the prek exception. The hook paragraph now says the hook stops the commit and the user restages, and that kmctl's published hook runs plain check. Pass.

## Checked

- Narrow round: I read the staged docs/how-to/upgrade-from-v1-3-to-v1-4.md around both changed passages and step 3.
- I checked the new wording against what I read in round 1. `.pre-commit-hooks.yaml` has the entry `kmctl check` with no --fix. The starter's `.pre-commit-config.yaml.jinja` passes `args: [--fix]`. The starter's `ci.yml.jinja` runs `prek run --all-files`. prek fails a hook that changes files. All of this agrees with the new text.
- Step 3 now writes `kmctl check --base origin/main`, which takes care of the round 1 note.
- Gates: I ran `gate_stamp upgrade-guide-v1-4` again and it was green: lint, format, tests, integration and r1 all exit 0.
- Checklist test-output-colour: no. The round changed no test or CLI output; I looked at the staged diff, where only the guide changed.
- Checklist cleanup-outside-tmp: no. The round changed no test that writes files; I looked at the same diff.

## Findings

- f1: resolved. The paragraph after the steps says that a hook running `kmctl check --fix` makes the next commit stop, and that the user stages the rewrite and commits again. It also says kmctl's published hook runs plain `kmctl check`, which changes nothing.
- f2: resolved. The sentence before "Before you start" now says plain `kmctl check` and the CI action pass. It also says the starter's prek hook running `--fix` fails, locally and in CI, until the rewrite is committed.
