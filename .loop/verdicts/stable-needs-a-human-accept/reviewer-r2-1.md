---
type: verdict
title: 'Verdict: stable-needs-a-human-accept reviewer round 2'
description: 'reviewer verdict for round 2 of stable-needs-a-human-accept: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-04T16:01:11+00:00'
slug: stable-needs-a-human-accept
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

All four findings are fixed. The f1 fix brings in a new defect. The `added` set has no `--relative`, so in a repository whose bundle sits in a subfolder (the action's `path` input, which suggest runs in as its working folder) its paths never match the relative paths `diff_ranges` returns. There, an added unaccepted stable record silently gets no suggestion. It is a one-flag fix, but it needs a test, so it blocks.

## Checked

- Narrow round: I read the changed code in action/agent.py (the `added` set and `unfilled_body`), decisions.py `accept_routes`, the MCP `check` tool's `no_drafts` Field, docs/start-here.md, docs/how-to/install-the-plugin-and-the-ci-action.md, the new test_suggest_unaccepted_skips_a_renamed_base_record and test_decisions_draft_names_every_accept_route.
- I re-ran my round 1 probe (/tmp/claude-1000/s/902321181474/scratchpad/probe/probe_rename.py): suggest now posts nothing for a renamed base record.
- I checked f5 with git from a subfolder (/tmp/claude-1000/s/902321181474/scratchpad/sub): `git diff --name-only --diff-filter=A -M A B -- .okf/decisions` prints `pkg/.okf/decisions/0001-a.md`, and with `--relative` it prints `.okf/decisions/0001-a.md`. action.yml runs suggest with `working-directory: ${{ inputs.path }}`. `diff_ranges` uses `--relative`, `on_base` uses `fork:./.okf/decisions`, and check_drafts uses added_files with `--relative`, so subfolder bundles are meant to work.
- `loopctl gate stamp` from the worktree: "stamp green: cfb78eebaff95df9b1ceadf838111d0f2e5e06eea3bc125950d4b93766167879 (12 passed, 0 failed)", the fingerprint in the briefing.
- checklist test-output-colour (draft): yes. The new tests match MCP tool data and review comment bodies, not CLI help or error text, so no colour can reach them.
- checklist workflow-input-injection (draft): yes. action.yml did not change in this round. The round-1 edits were description strings only.
- checklist cleanup-outside-tmp (draft): yes. The new suggest test works in pr_repo under tmp_path. The `added` set in action/agent.py only runs git and writes nothing.

## Findings

- f1 resolved: action/agent.py:2116 decides what is added from `git diff --diff-filter=A -M fork head`, and a pure rename is no longer added. The new test fails without the fix (per the implementer) and my probe passes.
- f2 resolved: `accept_routes` names Claude Code in VS Code and Antigravity and gives the chat-gated agent route, pinned by test_decisions_draft_names_every_accept_route. `no_drafts` names `unaccepted` and the push-a-draft behaviour.
- f3 resolved: the start-here.md table and both paragraphs of the CI install how-to now describe the dialog-less route and the unaccepted check correctly.
- f4 resolved: `unfilled_body` says "is a decision nobody has accepted yet".
- f5 (bug, blocking): add `--relative` to the `since` list at action/agent.py:2116 so its paths match `diff_ranges`. Add a suggest test where the bundle is in a subfolder of the git repository and suggest runs from that folder, asserting the unaccepted record gets its suggestion.

## Notes

None of the fixes touched the check side.
