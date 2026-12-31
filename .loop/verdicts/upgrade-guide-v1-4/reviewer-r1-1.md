---
type: verdict
title: 'Verdict: upgrade-guide-v1-4 reviewer round 1'
description: 'reviewer verdict for round 1 of upgrade-guide-v1-4: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-07T13:11:38+00:00'
slug: upgrade-guide-v1-4
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The guide's main steps hold up against the code: upgrade, run `kmctl check --fix` once, read the diff, commit the rewrite on its own. I checked what the rewrite does, that plain check passes before it, that `--base` reports no rewrite, that a second fix changes nothing, the accept and comment changes, and the review_due skip. All of it matches PR #143, main and the review-due worktree. Two claims about the pre-commit hook and CI are wrong, and row r2 asks for exactly those facts to be right, so this fails.

## Checked

- Gates: I ran `gate_stamp upgrade-guide-v1-4` myself. It came back green: lint, format, tests and integration all exit 0, and eval row r1 exits 0.
- r1: the page exists with description, stale_after and sources, `docs/how-to/README.md` lists it, and `kmctl check` passes.
- r2 (judgment): I read supersede.py, checks.py, `__init__.py` and mcp_server.py on origin/land/superseded-records-stand-out, accept.py and checks.py on main, and the review_due.py diff in the review-due-skips-deprecated worktree. To test it for real, I made a scratch worktree of the PR branch, put main's `.okf/` back (without PR #143's own new ADR 0088), and ran the commands:
  - plain `kmctl check` passed;
  - `kmctl check --fix` changed 26 files (25 deprecated records and the index). For example, ADR 0013 gained `> Superseded by [ADR 0014](...) on 2026-10-16.` under its title and a `Superseded by ADR 0014.` prefix on its description, and no body line changed;
  - `kmctl check --base main` passed with no rewrite warning. `check_rewrites` only compares records that were stable at the fork, and it ignores added lines anyway;
  - a second `--fix` changed nothing.
  I removed the scratch worktree afterwards.
- Accept: `kmctl accept` and the MCP tool share `without_comments`, and the action's suggestion writes the same bytes as `kmctl accept` (agent.py). `check_decision_comments` fails only an added record that is not a draft. Both match the guide.
- Review due: the worktree's `_page` returns None for a concept with `status: deprecated`. Matches the guide.
- Upgrade steps: they match docs/how-to/install-kmctl-with-apm.md (set `ref`, `apm install`, `kmctl init`) and the starter's `just upgrade` (copier update, then `just kmctl install init`). `apm.yml` pins with `ref:`, as the guide says.
- Pre-commit hook: I read `.pre-commit-hooks.yaml` (plain `kmctl check`, always_run), the starter's `.pre-commit-config.yaml.jinja` (`args: [--fix]`, comment "stage what it changed and commit again") and the starter's `ci.yml.jinja` (`prek run --all-files`). This led to f1 and f2.
- Test change: the new assertions still fail if a withdrawn guide comes back or a second guide claims the move to v1.0. The module docstring is still true.
- Checklist test-output-colour: no. The change adds no CLI output assertions; I looked at tests/test_upgrade_guide.py, whose `_cli_verbs` already strips ANSI codes.
- Checklist cleanup-outside-tmp: no. The changed test writes no files; I looked at tests/test_upgrade_guide.py.

## Findings

- f1: The hook paragraph says the hook runs `check --fix` and "folds it into that commit". In fact prek fails a hook that changes files, so the commit stops and the user restages. Only a hook with `args: [--fix]` (the starter's) rewrites anything; the published hook runs plain check, which passes. Suggested wording: with the starter's hook (or any kmctl-check hook given `--fix`), skipping step 2 stops your next commit after the rewrite; stage it and commit again, and it lands in that commit.
- f2: "Nothing fails before you run the fix" is too broad. A starter project's CI runs prek on every file with the hook at the bumped rev and `--fix`, and that job fails until the rewrite is committed. Say plainly that `kmctl check` and the CI action still pass, and that a prek job running the hook with `--fix` fails until the rewrite is committed.

## Notes

Step 3 says "gains one line under its title"; the code also adds a blank line around it. That is harmless. Step 3 also writes `kmctl check --base` without a ref, such as `origin/main`; adding one would help.
