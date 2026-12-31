---
type: verdict
title: 'Verdict: starter-suggest-job reviewer round 3'
description: 'reviewer verdict for round 3 of starter-suggest-job: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-03T09:00:29+00:00'
slug: starter-suggest-job
pass: reviewer
round: 3
body_schema: verdict/1
---

## Summary

Narrow round 3. f4 and f5 are fixed. The f5 fix left one small slip: a missing comma in the justfile row (f6, a nit). Label: fix.

## Checked

- Rendered starter/README.md.jinja with jinja2 using copier's default envops (keep_trailing_newline only, no trim_blocks), with kmctl_1_or_later true and false and pr_audit true. True: "accepts a decision.", a blank line, then Accept a draft, Fix a decision number clash, Commit, Require the check, The knowledge audit. Each bullet appears once, none is lost, there is no doubled list. False: the blank line, then Commit and Require the check. No audit bullet, as intended. The false render has two blank lines before "- **Commit.**" (the newline after `{%- endif %}` adds to the one kept before the if). Markdown renders this the same way, and the generated repo has no hook that flags repeated blank lines, so it is a note, not a finding.
- `uv run pytest packages/kmctl/tests/test_starter.py -q -k "readme or hooks_recipe or left_out"`: 6 passed, 77 deselected. test_starter_hooks_recipe_installs_the_commit_hook asserts "accepts a decision.\n\n- **Accept a draft.**", and test_starter_suggest_job_left_out_before_kmctl_1_0 asserts "accepts a decision.\n\n". Both would fail on the round-2 template.
- test-output-colour: yes. The narrow diff adds no assertion on CLI output; the README tests read rendered files, not terminal output. I looked at test_starter.py lines 679-713.
- workflow-input-injection: yes. starter/.github/workflows/ci.yml.jinja has no `${{ github.event.* }}` in any `run:` line (lines 22, 58, 60). The narrow diff did not touch the workflow.
- cleanup-outside-tmp: yes. The tests render into pytest's tmp_path. No rmtree and no /tmp path in test_starter.py.

## Findings

- f1, f2, f3: resolved in round 2; the narrow diff does not touch them.
- f4: resolved. starter/README.md.jinja:32 is now `{% if kmctl_1_or_later -%}`, which keeps the blank line at both pins (see Checked).
- f5: resolved. The how-to's justfile row now lists `hooks` ("install them as a git hook, so they run on each commit").
- f6: open, non-blocking nit. docs/how-to/start-a-repository-with-kmctl-starter.md:58 reads "`check` (`kmctl check` and `kmctl doctor`) `lint` (the pre-commit hooks) and `hooks` (...)". Add a comma after the check item: "... `kmctl doctor`), `lint` (the pre-commit hooks) and `hooks` ...".
