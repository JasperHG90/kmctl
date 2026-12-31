---
type: verdict
title: 'Verdict: ci-skip-accept-only plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of ci-skip-accept-only: reject.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T11:48:54+00:00'
slug: ci-skip-accept-only
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

R1 is settled. The spike rebuilt commit 49d58bbb's record from its parent byte for byte (stdout says EQUAL). The plan still fails on a premise it never lists. On a ready pull request, the commit that adds a draft never gets green test jobs, because they all need knowledge and knowledge fails on the draft. So the script finds no green ancestor and says run in the very case the ticket targets. The fix means letting the test jobs run when knowledge fails. That is a different CI design with its own cost, so the plan has to be rethought, not revised. Reject.

## Checked

- Spike 1: README outcome, stdout (EQUAL for the ADR 0077 record), stderr (only uv setup) and run.json (exit 0, at HEAD bd5463a6). It answers R1.
- .github/workflows/ci.yml: kmctl, kmaudit, repo and starter each have needs: knowledge, and tests has needs: [kmctl, kmaudit, repo] with if: always().
- action.yml: in fail-when-ready mode, a ready PR runs --no-drafts with --base, so the draft it adds fails knowledge.
- gh: run 46754807925 on 8152ec80 (parent of accept commit 49d58bbb) has knowledge failure and all four test jobs skipped. Run 46839476237 on 49d58bbb then ran in full.
- packages/kmctl/src/kmctl/accept.py accepted_text: its contract matches the plan's accept-only test.
- The plan's Problems, Goals and Outcomes, read against the Intent prose.

## Findings

- p1 (invalidates the plan): the parent of a real accept commit has skipped test jobs, not green ones, so the skip never fires in the main case. Fixing it means reordering the CI job dependencies, which is a different plan.
- p2: pull_request runs test the merge of head and base. Reusing an old green run while main has moved skips testing a new merge result, and the required check still goes green.
- p3: the fixes facts are misassigned. O2 skips the jobs but does not claim P1, while O1 and O3, which skip nothing, do.

## Notes

If the operator still wants this, a rethought plan could move the four test jobs to needs: prek, so they run even when knowledge fails, and record that trade-off in an ADR. With that change, the parent of an accept commit gets green test jobs and the walk works. Before writing that plan, compare the extra cost of running tests on every push that adds a draft against the 6 job-minutes saved per accept.
