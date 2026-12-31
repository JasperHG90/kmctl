---
type: verdict
title: 'Verdict: openviking-sync reviewer round 1'
description: 'reviewer verdict for round 1 of openviking-sync: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-05T08:32:46+00:00'
slug: openviking-sync
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The workflow is a faithful copy of loop-engineering-harness's, with the
role renamed to kmctl-openviking-sync, both localstack actions pinned to
92cc297 (main, 2026-12-04), and the Tailscale client-id and audience left
out. Leaving them out is correct: at that commit lab-auth reads the job's
OIDC subject and picks the matching identity when no client id is given.
The new tests catch every mutation I tried. One non-blocking docs finding:
the architecture overview lists every other workflow but not this one.

## Checked

- Gates: `loopctl gate stamp` from the worktree gave lint, format, tests,
  integration, eval-row r1 and r2 all pass; "stamp green:
  5dab1dba99e6a3be02089504706b654d4da57f95656061d5441a2f1f92244d7a".
- Workflow vs harness: diffed by eye. The only changes are the comment
  lines, the role, the pins and the dropped tailscale inputs. I read
  localstack's lab-auth and openviking-sync action.yml at 92cc297 (via gh
  api). lab-auth's tailscale-client-id defaults to empty, which picks the
  identity from the OIDC subject. openviking-sync takes the prefix from
  GITHUB_REPOSITORY (so JasperHG90/kmctl/), docs and .okf by default, and
  credential role ci-<vault role>. Commit 92cc297 exists and was made on
  2026-12-04.
- r1: I mutated the workflow and ran both new tests against each change.
  Adding pull_request, dropping the .okf path, adding a branch, contents
  write, another environment, cancel-in-progress true, another role, and the
  sync step before lab-auth were each caught. The tests check top-level
  permissions exactly and that the job has none of its own.
- r2: an unpinned `@main` on lab-auth fails the pin test for
  openviking-sync.yaml, and the test asserts `lines` is non-empty.
- checklist test-output-colour: no. The new tests match no CLI help or
  error text (I read both tests in tests/scripts/test_workflows.py). Not
  applicable, so no finding.
- checklist workflow-input-injection: yes. openviking-sync.yaml has no run:
  steps. The two composite actions it calls pass every input through env:
  (lab-auth's tailscale-identity and login steps, openviking-sync's single
  step).
- checklist cleanup-outside-tmp: yes. The new tests only read the workflow
  file and create nothing outside tmp_path.
- Decision record: none needed. The new tests enforce the choice, and it
  follows the existing pattern of pinning untagged localstack actions.

## Findings

- f1 (docs, non-blocking): the overview's releases subgraph and its Depicts
  section name release.yml, release-tag.yml, ci.yml, knowledge-audit.yml and
  knowledge-audit-pending.yml. They do not name openviking-sync.yaml, a new
  path by which the bundle leaves the repository. Add it to Depicts, with a
  sentence or a node saying it mirrors docs/ and .okf/ to the ov-sync bucket
  on a push to main. A plain fix is enough.

## Notes

The comment "The kmctl-openviking-sync role accepts only this file on main"
describes the Vault role the operator will add in localstack. It is true
only once the operator sets that role up that way, which the plan leaves out
of scope.
