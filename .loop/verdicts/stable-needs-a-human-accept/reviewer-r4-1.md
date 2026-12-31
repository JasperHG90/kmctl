---
type: verdict
title: 'Verdict: stable-needs-a-human-accept reviewer round 4'
description: 'reviewer verdict for round 4 of stable-needs-a-human-accept: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-04T16:41:05+00:00'
slug: stable-needs-a-human-accept
pass: reviewer
round: 4
body_schema: verdict/1
---

## Summary

f6 is fixed. `repo_prefix` (`git rev-parse --show-prefix`) adds the folder's path to each posted suggest, unfilled and renumber comment's `path` and blob link. The base listings in suggest, renumber and kmctl's `_decision_names` now use `ls-tree --full-tree`, so they list the base's records from a subfolder. Each change has a test that asserts the root path, or that a base draft passes. The fix breaks nothing at the repository root: there the prefix is "" and `--full-tree` lists the same names. Nothing is left to fix.

## Checked

- Read `repo_prefix` (action/agent.py:1648), `_flag_renumbers` (action/agent.py:1960-2015), the suggest setup and payload (action/agent.py:2120-2165), and `_decision_names` (packages/kmctl/src/kmctl/checks.py:416-437).
- The comment markers (SUGGEST_MARK, UNFILLED_MARK, RENUMBER_MARK) still use the folder-relative path on both the write and the lookup side, and nothing in agent.py compares a comment's `path` field. So matching, editing and resolving earlier comments still works, and comments already posted at the root keep their markers.
- I checked the ls-tree cause in a scratch repository (/tmp/claude-1000/s/902321181474/scratchpad/sub/pkg). From the subfolder, `git ls-tree --name-only HEAD:./.okf/decisions` prints nothing, and with `--full-tree` it prints `0001-a.md`. The `./` is still resolved against the working folder.
- The only other ls-tree is candidates.py:175. It passes a path argument, which git resolves and prints relative to the working folder, so it is unaffected, as the implementer said.
- New tests: test_suggest_unaccepted_record_in_a_subfolder_bundle_gets_the_suggestion and test_suggest_renumber_comment_in_a_subfolder_bundle_names_the_root_path assert the root-relative `path` and the blob link. test_draft_base_in_a_subfolder_bundle_passes asserts that `kmctl check --no-drafts --base main` passes a draft already on the base when the bundle sits in pkg/.
- `loopctl gate stamp` from the worktree: "stamp green: 0bec5138bed3776a03b13e6a751efdbf3738a895921aa2e4471a79fe55fa0a7f (12 passed, 0 failed)", the fingerprint in the briefing.
- checklist test-output-colour (draft): yes. The new tests match review comment JSON or an exit code, not CLI help or error text.
- checklist workflow-input-injection (draft): yes. action.yml did not change in this round.
- checklist cleanup-outside-tmp (draft): yes. The new tests build outer/pkg under tmp_path, and the shutil.move in test_check.py stays inside tmp_path. `repo_prefix` and `--full-tree` only read git.

## Findings

- f1, f2, f3, f4: resolved in round 2.
- f5: resolved in round 3.
- f6 resolved: posted paths and links start with `repo_prefix` (action/agent.py:2005, 2160-2161, 1984), and the base listings use `--full-tree` (action/agent.py:1971, 2126; checks.py:429), with the three subfolder tests above.

## Notes

The implementer reported 1914 tests passing. Earlier rounds' stamps ran 2212 in the tests gate. The stamp's own counts are the authority, and its tests gate passes.
