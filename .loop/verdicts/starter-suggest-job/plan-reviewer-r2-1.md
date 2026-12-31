---
type: verdict
title: 'Verdict: starter-suggest-job plan-reviewer round 2'
description: 'plan-reviewer verdict for round 2 of starter-suggest-job: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-03T07:57:10+00:00'
slug: starter-suggest-job
pass: plan-reviewer
round: 2
body_schema: verdict/1
---

## Summary

All three round-1 findings are answered, and the r5 upgrade test can be built from what test_starter.py already does. No open risk could break the plan.

## Checked

- The revised plan and rows.json, against my round-1 verdict.
- starter/.github/workflows/ci.yml.jinja, starter/.pre-commit-config.yaml, starter/justfile.jinja (check-install), copier.yml.
- packages/kmctl/tests/test_starter.py: the `template` fixture, `_copier`, `test_upgrade_keeps_content_added_below_the_pins` and `test_just_upgrade_from_a_template_without_anchors_stops_on_its_conflicts`. Also tests/helpers.tree_repo.
- docs/how-to/install-the-plugin-and-the-ci-action.md (lines 56, 199, 331) and docs/how-to/start-a-repository-with-kmctl-starter.md:64.

## Findings

- p1: resolved. The upgrade placement and r5 answer it, and r5 is feasible (below).
- p2: resolved. O2's touches and r2 cover the rename and the how-to line.
- p3: resolved. O4 and r6 add the install job and drop the private-repository lines.

### r5's "rendered before this change" upgrade is feasible

The `template` fixture is `tree_repo(...)`. It copies this tree's working files into a new git repository with one commit, tagged v<version>, so it has no history from the real repository. A test therefore cannot check out a pre-change commit from it. It does not need to, because there is a working precedent. `test_just_upgrade_from_a_template_without_anchors_stops_on_its_conflicts` clones the fixture, edits the template files back to their older form, commits, tags `v0.0.1`, renders with `copier copy --vcs-ref v0.0.1`, then updates to the fixture's tag. Copier needs both versions in one repository, and that clone holds both. r5's pre-change case can work the same way: in the clone, drop the suggest and install jobs, rename `.pre-commit-config.yaml.jinja` back to the plain file without the kmctl repo and anchor (restoring the old header comment), then commit and tag. Reading old files with `git show v1.0.0:...` from ROOT would also work locally, but it depends on the CI checkout having the tag. Rebuilding the old files in the clone is the safer choice. The rename does not matter to copier, which compares rendered output and not template file names.

The merges should be clean. In ci.yml, the new jobs go between `lint` and `knowledge`. The surrounding context is the end of `lint` and the `knowledge:` header. A project's own content sits after the anchor at the end of the file, well away from those lines. In the pre-commit config, the new lines change the header comment and add lines right after `repos:`. A pre-change project's own hooks sit further down. Only a hand edit to the header comment would conflict, which is acceptable.

## Notes

- r6's grep `'repository is private'` matches lines 56 and 199 of the CI how-to. It misses line 331, where the phrase wraps ("While the kmctl repository / is private, the job needs a token..."). That paragraph also says "which is why the starter's workflow leaves the job out", which O4 makes false. The prose already says all of these lines go, so a builder should remove line 331 too even though the grep would pass without it. Something like `grep -Pzo 'repository\s+is private'` would catch the wrapped form.
- r5 asserts that the pre-change project gains the suggest job, the install job and the hook, so it spans O1, O2 and O4, which each have `needs: none`. If plan.split ever separated them, that row would have to split with them. At this size a split is unlikely, so I am not raising a finding.
- On a project's first push before `just bootstrap` has committed `apm.lock.yaml`, the install job's `apm install --frozen` will fail. The starter how-to has users bootstrap first, so this is behaviour to confirm while building, not a risk to the plan. The runner also needs `just` installed for that job, which is a build detail.
