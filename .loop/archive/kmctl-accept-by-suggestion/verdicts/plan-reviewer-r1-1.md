---
type: verdict
title: 'Verdict: kmctl-accept-by-suggestion plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-accept-by-suggestion: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:23:56+00:00'
slug: kmctl-accept-by-suggestion
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works: the spike shows a committed suggestion is authored by the person, starts a `pull_request` run and leaves a record that passes `kmctl check --no-drafts` and strict OKF validation; the one failure it saw (summary freshness) is removed by `kmctl-drop-summary-ack`, a declared dependency. Risk 1 (where the suggestions are posted) is settled by the operator's acceptance. The code the plan names exists as described. Two premise findings: file-level scoping can still fail a PR on a draft already on main, against the operator's hard requirement, and O4's touches miss the explainer page and the new record.

## Checked

Read the plan, the empty eval, proposal item 5, the prototype `.okf/prototypes/accept-by-suggestion/` README (results and conclusion), `check_drafts` (`checks.py:688`, unscoped today), `branch_changes` (`review_due.py:351`, file names from `git diff base...HEAD`), `knowledge-ci.sh` (drafts modes; base is fetched only after `kmctl check` runs today), `action.yml` (modes checks/pending/previous/audit/publish; kmctl installed only in checks mode), `action/agent.py` (a uv script that "needs nothing from kmctl"; `COMMENT_MARK` line 56, `find_comment` line 1271 lists issue comments), `.github/workflows/ci.yml` (`uses: ./`, `fetch-depth: 0`, `pull_request` with `ready_for_review`), and the `--base` plans of `kmctl-okf-indexes` and `kmctl-decision-bar`, whose meanings are compatible with this one. depends_on matches real needs: `accept.py`'s shared function from `kmctl-cut-ceremony`, the summary check removal from `kmctl-drop-summary-ack`, and the explainer page from `kmctl-briefing-ci-explainer`.

## Findings

- p1: `kmctl mv` rewrites links in every page that links the moved concept (`mv.py`), including decision records. A PR that renames one concept linked from ADR 0060 to 0063 (drafts on main today) changes those files, so `--base` puts them in scope and the ready PR fails on drafts its author did not write and may not be the person to accept. The intent calls "a draft already on main never fails another person's pull request" a hard requirement; O1's "a body edit to a base draft fails it" and O5's test (branch touches only other files) do not settle this case. Decide what brings a base draft into scope and add the mv case to O5.
- p2: O4's touches leave out `docs/explanation/what-you-do-and-when.md`, which the prose extends and which is why this ticket depends on `kmctl-briefing-ci-explainer`, and the new record file that changes ADR 0050. plan.split reads touches, so add both.

## Notes

`find_comment` reads issue comments; suggestions are pull request review comments (`pulls/N/comments`), and outdatedness comes from a different field there, so the marker lookup is new code, not a reuse. In this repository the action runs as `uses: ./`, so the `suggest` job's kmctl is the PR's own, not a pinned one; that only matters for same-repository PRs, whose token the author already controls, and fork PRs get a read-only token as the plan says. The verified entry names the PR author even when a reviewer clicks the button; the proposal decided that, so it is not a finding. These are answered by building.
