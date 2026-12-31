---
type: verdict
title: 'Verdict: starter-suggest-job plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of starter-suggest-job: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-03T07:53:55+00:00'
slug: starter-suggest-job
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works: a rendered project can run kmctl's kmctl-check hook from kmctl's repository at `kmctl_ref`, and the integration test can exercise it through a file:// clone, which I confirmed by running it. Three gaps block the plan. Nothing checks that `just upgrade` keeps the new pins and the user's own content without a conflict (p1). O2's touches leave out the `.jinja` rename and the how-to line it makes false (p2). The scope leaves out the CI install-drift job, which was held back only because kmctl's repository was private, and it is now public (p3).

## Checked

- copier.yml, everything under starter/, packages/kmctl/tests/test_starter.py (render, upgrade and bootstrap tests), tests/helpers.tree_repo, and the consumer fixture.
- .pre-commit-hooks.yaml, ADR 0044, and test_pre_commit_hook_runs_from_another_repo.
- docs/how-to/install-the-plugin-and-the-ci-action.md steps 4 and 5, keep-decision-numbers-unique.md, action.yml's modes, kmctl's scaffold (.gitattributes) and the CLI's drafts default.
- A scratch run of prek 0.5.5 with the kmctl-check hook from a bare file:// clone, reached through a git `insteadOf` rewrite.
- The visibility of both repositories, with `gh repo view`.

## Findings

- p1: the upgrade path is not placed or tested (missing, blocking).
- p2: O2's touches leave out the .jinja rename and the how-to (premise, blocking).
- p3: the CI install-drift job is out of scope although the reason for leaving it out is gone (missing, blocking).

## Notes

The rest of the gap check, against what kmctl ships:

- **Action modes.** The audit workflows (pr_audit) already use previous, audit, publish and pending, plus `/audit` on a comment. The plan adds suggest. checks already runs in `knowledge`. Nothing else is missing.
- **`kmctl init`'s scaffold, `.gitattributes` included, and the APM package's MCP servers and SessionStart hook.** The starter gets all of these through `just bootstrap` (`kmctl init`, `apm install`), so they are not gaps.
- **Merge queue.** keep-decision-numbers-unique.md offers a merge queue as an alternative. A rendered ci.yml has no `merge_group` trigger, so a project that picks a merge queue and requires `knowledge` would stall. The plan's README walks "branches kept up to date", which is fine as long as the README does not recommend a merge queue without that trigger.

Feasibility of the hook. I ran a scratch check outside .loop/: a copy of this tree, committed and tagged v9.9.9, then cloned bare. A consumer repository whose config names `repo: https://github.com/JasperHG90/kmctl`, `rev: v9.9.9`, `kmctl-check` with `args: [--fix]` used a GIT_CONFIG_GLOBAL `insteadOf` pointing at the file:// bare clone. Running `uvx prek@0.5.5 run --all-files` there cloned through the rewrite, installed `./packages/kmctl` as the extra dependency (ADR 0044), ran `kmctl check --fix` and wrote docs/how-to/README.md. So the r4 integration test can exercise the hook the way `_bootstrap` already rewrites the URL, and the bumped tag survives the bare clone. The hook fails on a repository with no docs/README.md, so in r4 it must run after `just bootstrap`, as the test already does. `kmctl check` without `--no-drafts` passes drafts, so the hook will not fail a draft decision locally or in the lint job. The hook has existed with `--fix` since v0.4.0, the oldest kmctl_ref the validator takes, and each tag's `.pre-commit-hooks.yaml` matches its own layout, so older pins work too.

2.0 facts otherwise match the prose: O3 needs O1 (the README walks the suggest comments), and each outcome ships alone.
