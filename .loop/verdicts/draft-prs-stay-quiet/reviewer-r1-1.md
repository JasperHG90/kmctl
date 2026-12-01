---
type: verdict
title: 'Verdict: draft-prs-stay-quiet reviewer round 1'
description: 'reviewer verdict for round 1 of draft-prs-stay-quiet: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T09:16:06+00:00'
slug: draft-prs-stay-quiet
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan says. On a draft pull request's event, `status ... pending` and `suggest` post nothing, print a skip line and exit 0. On a ready pull request both act as before. `success` and `failure` still post, `workflow_dispatch` is never treated as a draft, `checks` mode has no draft condition, and this repository's pending workflow gets the `!github.event.pull_request.draft` guard. The docs match the code. Gates and all three eval rows are green on my own run.

## Checked

- Gates: I ran `loopctl gate stamp` from the worktree. lint, format, tests, integration and eval rows r1, r2 and r3 all passed. Result: "stamp green: d94de2c4...9456".
- Code: `draft_pull_request()` in action/agent.py returns True only when `GITHUB_EVENT_NAME` is pull_request or pull_request_target and the payload's `pull_request.draft` is true. A missing path or bad JSON counts as not a draft, so the agent keeps acting, which is the safe default. `status` skips only when the state is `pending`. `suggest` skips before it imports kmctl or calls gh. Publish calls `status success/failure` from the knowledge-audit workflow, which is not a pull_request event, and the code would post on a draft even if it were. That is the right choice: a finished audit's result should land.
- Ready for review: ci.yml, this repository's knowledge-audit-pending.yml and the starter's knowledge-audit-pending.yml.jinja all list `ready_for_review`. On that event the payload says draft is false, so both modes run then.
- workflow_dispatch: `test_a_dispatch_is_never_a_draft_pull_request` posts a pending status under a workflow_dispatch payload.
- checks mode: `test_checks_run_on_a_draft_pull_request` asserts that no checks-mode step `if` mentions draft. It then runs knowledge-ci.sh on a draft pull_request event and checks the summary.
- Row r1: the action-level tests run the real action.yml step scripts, with a stub uv that runs agent.py for real and a gh that records its calls. They assert no gh call and the skip line on a draft, and the statuses POST on a ready pull request. The agent-level tests cover pending (draft and ready), success and failure on a draft, and suggest (draft: no comment and the skip line; ready: one comment). Each would fail if the draft check broke.
- Row r2: the checks test above, plus the grep for the new how-to paragraph.
- Row r3: `test_pending_workflow_skips_a_draft_and_runs_when_ready` pins `ready_for_review` and the draft clause. The existing test pins the whole `if` string.
- Autouse fixture: in tests/test_agent.py, only `draft_pull_request` reads `GITHUB_EVENT_*`. The fixture stops CI's own draft event from changing the agent tests, and it hides no real dependency. The subprocess tests in test_action.py that inherit os.environ (`_run_step`) use a stub uv that only records arguments and never runs the agent, so CI's event cannot affect them.
- Docs: I read the action.yml input description and step comments, the agent's `status` and `suggest` help and docstrings, the install how-to's new paragraph and its pending-workflow example, and the starter how-to's table row. All agree with the code.

## Findings

None.

## Notes

The `mode` input description in action.yml now has one unwrapped long line ("ready_for_review to the workflow's pull_request types. suggest, in a job of its own on pull_request"). This is formatting only. A pull request that goes back to draft (`converted_to_draft`, not a listed type) keeps whatever status it had, and its next push gets none. A draft cannot merge, and `ready_for_review` posts the pending status again, so this is fine.
