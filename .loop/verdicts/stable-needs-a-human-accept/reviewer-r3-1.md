---
type: verdict
title: 'Verdict: stable-needs-a-human-accept reviewer round 3'
description: 'reviewer verdict for round 3 of stable-needs-a-human-accept: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-04T16:17:50+00:00'
slug: stable-needs-a-human-accept
pass: reviewer
round: 3
body_schema: verdict/1
---

## Summary

f5 is fixed. The added-records diff takes `--relative`, and the record read uses `HEAD:./path`. The new subfolder test fails without either change (I checked the code paths; the implementer says they ran it). Getting the subfolder path this far shows one more gap. The comment's `path` and link are relative to the bundle folder, while GitHub needs them from the repository root. On a real pull request, a subfolder bundle still gets no comment. This was already broken on main and is wider than this ticket: renumber comments have the same problem, and drafts never reached the post at all. So it does not block this ticket. I suggest a follow-up ticket.

## Checked

- Narrow round: action/agent.py:2116 (`--relative` added to `since`), action/agent.py:2130 (`git show {head}:./{path}`), and the new test test_suggest_unaccepted_record_in_a_subfolder_bundle_gets_the_suggestion at tests/test_agent.py:2644.
- main had `git show {head}:{path}` (action/agent.py:2107 on main), so subfolder suggest failed there for drafts too. The `./` fix is right: git resolves `REV:./path` against the working folder.
- The comment payload (`"path": path` at action/agent.py:2145) and the link (`{blob}/{path}`) both use the folder-relative path. Nothing adds the folder prefix (`git rev-parse --show-prefix`). The renumber payload at action/agent.py:1992 does the same.
- `loopctl gate stamp` from the worktree: "stamp green: 181b6529aaccecef7348b07d67708e54ff6630d7ee6305f53c725d0b1d70de4b (12 passed, 0 failed)", the fingerprint in the briefing.
- checklist test-output-colour (draft): yes. The new test matches review comment JSON from the fake gh, not CLI help or error text.
- checklist workflow-input-injection (draft): yes. action.yml did not change in this round.
- checklist cleanup-outside-tmp (draft): yes. The new test builds `outer/pkg` under tmp_path. Its fake gh writes review.json under tmp_path. The suggest change only runs git.

## Findings

- f1, f2, f3, f4: resolved in round 2, and not sent back this round.
- f5 resolved: the `added` set uses `--relative` at action/agent.py:2116, so its paths match `diff_ranges`. The new subfolder test covers it.
- f6 (bug, not blocking): in a subfolder bundle, suggest needs to prefix each comment's `path` and blob link with the folder's path from the repository root (`git rev-parse --show-prefix`). The new test should then assert the root-relative path. It was broken on main before this ticket, it also affects renumber comments, and it is outside this plan, so I suggest fixing it in its own ticket rather than here.

## Notes

This was the last round under the cap. This ticket's own behaviour is correct for bundles at the repository root.
