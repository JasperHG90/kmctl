---
type: verdict
title: 'Verdict: starter-suggest-job reviewer round 2'
description: 'reviewer verdict for round 2 of starter-suggest-job: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-03T08:46:51+00:00'
slug: starter-suggest-job
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

All three findings sent back are fixed. The version gate works at copy and at copier update, both ways. I tested this on a real template repository, not only the unit tests. The fix leaves two small slips that need no second look: a lost blank line in the rendered README (f4) and the how-to's justfile row, which leaves out `just hooks` (f5). Label: fix.

## Checked

- Narrow round: I read the diff of copier.yml, the renamed audit workflow files, README.md.jinja, justfile.jinja, the how-to and the new and changed tests.
- Tests: `uv run pytest packages/kmctl/tests/test_starter.py -q` gave 81 passed, 2 deselected. Per the briefing I did not run a full `loopctl gate stamp` (stamp e706ade9).
- The new tests assert the right thing. test_starter_suggest_job_left_out_before_kmctl_1_0 renders at v0.18.0 and asserts there is no suggest job, knowledge comes last, and the README has no Commit suggestion or Renumber text. test_starter_pr_audit_needs_kmctl_1_0 passes `pr_audit=true` at v0.18.0 and asserts the workflows folder holds only ci.yml. So it would fail if someone dropped the `and kmctl_1_or_later` from the file names. test_starter_hooks_recipe_installs_the_commit_hook asserts the recipe text and the README line.
- Real copier runs: I built a template repository in the scratchpad from main (tag v9.0.0, the old template) and this tree (tag v9.0.1), then ran copier 9.19.1 against it.
  - New project at v1.0.0 with pr_audit=true: `.copier-answers.yml` holds pr_audit and the audit answers, and does not hold kmctl_1_or_later. So the hidden variable is never stored, and every update computes it again from the current kmctl_ref.
  - Update to v1.2.0 with `--defaults --data kmctl_ref=v1.2.0` (the form `just upgrade` uses): pr_audit stays true, both audit workflows stay, and the README keeps /audit. This answers the briefing's first question: yes.
  - A project made by the old template at v1.0.0 with pr_audit=true, updated to the new template: it keeps the audit and gains suggest, with no conflicts.
  - Downgrade to v0.18.0: copier deletes both audit workflows, drops pr_audit, audit_model and audit_base_url from the answers, and drops the suggest job and the README's accept, renumber and audit bullets. There are no conflicts. A project from the old template at v0.18.0 with pr_audit=true (broken before, because pending and previous are unknown modes there) loses the workflows the same way when it updates. That still happens when the user had added a step below the anchor. copier removes files the template no longer renders, and git shows the deletion, so I note it rather than raise it.
  - Upgrading again from v0.18.0 to v1.3.0 with `--defaults`: pr_audit comes back false, so after a round trip below 1.0 the audit stays off until the user re-answers. That follows from hiding the question and I judge it acceptable (see Notes).
  - Safety of the computed `when: false` default: `--data kmctl_ref=main` still stops at kmctl_ref's validator, which runs before the default is computed, so int() never sees a branch name. A `--data kmctl_1_or_later=true` override is honoured, the same way as apm_version. kmctl_ref is now asked before pr_audit, which the `when` needs.
- I checked that the kmctl-check hook exists in `.pre-commit-hooks.yaml` at v0.4.0, v0.13.0, v0.18.0 and v1.0.0, so the ungated hook is safe at old pins.
- I searched for the old audit file names. Only a historical fixture JSON names them.
- Checklist test-output-colour (draft): yes. I looked at the three new tests in test_starter.py. They parse rendered files and match no CLI help or error text.
- Checklist workflow-input-injection (draft): yes. I looked at ci.yml.jinja. This round added no run: line. The suggest job's only `{{ }}` is the template-time kmctl_ref inside `uses:`, and kmctl_ref's validator limits it to a tag.
- Checklist cleanup-outside-tmp (draft): yes. I looked at the new tests. They write only under tmp_path, through _copier and _render_ci.

## Findings

- f1: resolved. copier.yml computes kmctl_1_or_later and gates pr_audit's `when` on it. The audit file names are gated on `pr_audit and kmctl_1_or_later`. ci.yml.jinja gates the suggest job, and README.md.jinja gates the bullets. The tests above and my copier runs confirm all of it.
- f2: resolved. starter/justfile.jinja has `hooks: uvx prek@0.5.5 install`, and the README says to run `just hooks` once.
- f3: resolved. The how-to's "Keep a project current" paragraph now names `.pre-commit-config.yaml`.
- f4: open, non-blocking. `{%- if kmctl_1_or_later %}` eats both newlines before it, so "Only a person accepts a decision." runs straight into "- **Accept a draft.**", or into "- **Commit.**" below 1.0. GitHub still renders a list, but the Markdown is cramped and unlike the rest of the README. Use `{% if %}` with a trailing `-%}`, or keep a blank line outside the block.
- f5: open, non-blocking. The how-to's `justfile` row names every recipe up to `lint` but not `hooks`. Add "and `hooks` (install the pre-commit hooks as a git hook)".

## Notes

After a downgrade below v1.0.0, copier drops pr_audit and the custom audit_model and audit_base_url from the answers. A later `just upgrade` to v1.0.0 or later then leaves the audit off. A downgrade to a pin whose action cannot run the audit is rare, and re-answering (`--data pr_audit=true`) restores it. The how-to row could say this in one clause, but I am not raising it.
