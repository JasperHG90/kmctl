---
type: verdict
title: 'Verdict: starter-pr-audit plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of starter-pr-audit: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-27T12:57:45+00:00'
slug: starter-pr-audit
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach holds. Spike 3 settles the one listed risk: its script builds a
scratch template with a file named `{% if pr_audit %}audit.yml{% endif %}.jinja`,
checks the default copy writes nothing, `pr_audit=true` writes the pin, and
`copier update --defaults --data ref=v2` moves the pin and keeps a step added
below the anchor with no conflict marker. That is the real template's
mechanism (`_subdirectory`, `_templates_suffix: .jinja`, `just upgrade` is
`copier update --defaults --data kmctl_ref=REF`).

## Checked

Checked and not a risk:
- scripts/release.py rewrites `uses: JasperHG90/kmctl@` only in DOC_FILES and
  moves `kmctl_ref` in copier.yml; it never reads starter/. The starter pins
  through `{{ kmctl_ref }}`, so a second starter workflow needs no release change.
- `just upgrade` (starter/justfile.jinja:78) is a plain `copier update`; it
  assumes no workflow file. The anchor tests name ci.yml.jinja and apm.yml.jinja
  explicitly, so a new conditional file does not disturb them, and GENERATED in
  test_starter.py stays right for the default because the file is not written.
- Skipping on an empty secret is doable: a run step with
  `env: KEY: ${{ secrets.AUDIT_API_KEY }}` writes an output and a notice, and the
  kmctl step's `if:` reads that output. Without it the action fails only when a
  page is in scope (it calls no model otherwise), so the skip is what keeps the
  job green.
- In the audit job the kmctl step has `timeout-minutes`, `env` and `with` lines
  below the pin; the anchor goes after them, several unchanged lines from the
  pin, so copier's merge stays clean as in the spike.

## Findings

- p1: O2's title names kmctl's README but its touches name the install how-to; the facts and the prose disagree on what O2 changes.

## Notes

For the builder, not a plan risk: copier.yml sets no `_envops`, so Jinja reads
`{{ ... }}` inside every `${{ ... }}` in the new workflow. Wrap those in
`{% raw %}` (or emit them from Jinja); the r1 and r3 tests will show it at once.
