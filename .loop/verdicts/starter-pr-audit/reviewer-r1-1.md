---
type: verdict
title: 'Verdict: starter-pr-audit reviewer round 1'
description: 'reviewer verdict for round 1 of starter-pr-audit: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-27T13:18:14+00:00'
slug: starter-pr-audit
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. The workflow it writes matches the
install how-to's example and what action.yml needs. Copier skips the file by
default, keeps the two model answers out of the answers file when pr_audit is
false, and `copier update` really merges both pins. One small bug remains:
the model and URL answers are written into the YAML without quotes. It does
not block, because quoting them is a simple fix.

## Checked

- Stamp: I did not rerun it, as the caller asked. `loopctl gate verify` on
  the worktree says "the commit gate allows this tree". I ran the six new
  tests myself with `uv run pytest -q packages/kmctl/tests/test_starter.py -k
  "pr_audit or audit_pins or audit_questions"`: 6 passed.
- Workflow against action.yml and the how-to example: the pull_request trigger
  types, top-level `contents: read`, the same-repo `if` on both jobs, and
  `!cancelled()` in a `${{ }}` block on publish all match. So do
  `pull-requests: write` on publish only, `fetch-depth: 0` and
  `persist-credentials: false` on the audit checkout, `persist-credentials:
  false` on the publish checkout, `timeout-minutes: 40`, and both pins at
  `kmctl_ref`. A step mapping with `if`/`env`/`with` before `uses` is valid,
  because YAML key order does not matter.
- Missing key: when the key-check step leaves the kmctl step out, no artifact
  gets uploaded. In publish, download-artifact has `continue-on-error: true`,
  and `agent.py publish` returns 0 when there is no report.json (line 836).
  So "posts nothing" holds and the job does not fail. `{% raw %}` wraps every
  GitHub expression.
- Validators: both start with `pr_audit and`, so Jinja stops at the first
  false value and never reads `audit_base_url` when pr_audit is false.
- r1: the test parses the rendered YAML and checks the trigger, both `if`s,
  the permissions (none on audit), the checkout options, both `uses` lines at
  TAG, the exact `with` and `env` of the audit step, its `if`, and that
  publish holds no secrets. It covers fails_when.
- r2: the test is parametrized over the default and pr_audit=false. It checks
  the exact file set and that neither model key is in .copier-answers.yml.
- r3: the test runs the key-check step's real `run` script in bash with an
  empty key and with a set key. It checks GITHUB_OUTPUT, the notice and the
  exit code, plus step order and the step's `if`.
- r4: OLD_REF (v0.13.0) is a kmctl_ref value, not a template ref. The copy and
  the update both use the template at HEAD with pr_audit=true. Copier
  renders HEAD with the old answers and HEAD with the new answers, then
  applies that diff to the project's edited file. That is the same three-way
  merge `just upgrade` runs (it also uses `--defaults --data kmctl_ref=`).
  The test adds a step below each anchor, commits, updates, and checks for no
  unmerged paths, no conflict markers, no old ref, two new pins, and that
  the project's step is still last in both jobs. It exercises the merge it
  claims to.
- r5: the docs test checks the four names in the starter how-to and
  `pr_audit` in the install how-to. The install how-to adds no `uses:` line.
- Docs: the starter how-to table matches copier.yml's defaults and help text.
  "A push that changes no such file calls no model" matches action.yml ("With
  nothing in scope it calls no model").
- No checklist lines were printed for this round.

## Findings

- f1: `model: {{ audit_model }}` and `base_url: {{ audit_base_url }}` go in
  without quotes. I checked with yaml.safe_load: a Cloudflare Workers AI name
  such as `@cf/meta/llama-3.1-8b-instruct` raises a ScannerError, because `@`
  is a reserved YAML indicator. `foo #bar` silently turns into `foo`. Copier
  writes the broken workflow and reports no error. The fix is to quote both
  values, for example `{{ audit_model | tojson }}`, which still parses to the
  same string in the r1 test. Blocking is false because the fix is plain.

## Notes

The existing projects' `just upgrade` uses `--defaults`, so they get
pr_audit=false without being asked. That fits the opt-in intent.
