---
type: verdict
title: 'Verdict: kmctl-briefing-ci-explainer reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-briefing-ci-explainer: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T19:07:02+00:00'
slug: kmctl-briefing-ci-explainer
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. The briefing drops the due count in text and JSON and no longer imports review_due. The CI checks mode runs `kmctl check` alone but keeps the unshallow and base fetches. ADR 0070 supersedes ADR 0029 and keeps I1. The docs, README, manifesto and overview no longer say the briefing or CI shows what is due. The new explainer walks the six steps in plain words. One citation outside the plan's touch list still points I1 at the superseded ADR. That is a one-line docs fix and needs no second look, so the verdict is fix.

## Checked

- Diff: read the whole staged diff against main and every changed source file in full: briefing.py, knowledge-ci.sh, action.yml, the starter workflow, plugin.py, hooks.json, the four test files, ADR 0070, ADR 0029, the decisions index, the manifesto, summary, overview, the docs pages and the README.
- Gates: `loopctl gate stamp` from the worktree; result quoted under Notes.
- r1: ran its command (6 passed). `test_briefing_shows_no_due_count` builds a repo where review due lists the manifesto, then asserts the exact state line and an exact `state` dict with no `due` key. `test_briefing_module_does_not_call_review_due` parses briefing.py's AST for the import and the name. `test_briefing_help_says_nothing_due` and `test_hook_description_says_nothing_due_and_matches_hooks_json` check the help, HOOK_DESCRIPTION and equality with the shipped hooks.json. The token budget test is selected. All of these test the row's fails_when.
- r2: ran its command (4 passed). The pull request and push tests use a fake kmctl that crashes on any `review` verb and assert that the only summary heading is `## kmctl check`. The shallow-clone test deletes origin/main, then asserts the run unshallowed the clone and fetched the base. A static test also checks the script for both fetches. Together these cover every fails_when clause.
- r3: ran its grep plus test_docs (no match, 16 passed). I also grepped "review due|due for review|what is due" over docs/, the README, the manifesto, summary and overview. Every remaining hit describes on-demand review due or /audit, not the briefing or CI.
- r4: ran its command (4 explainer tests passed, `kmctl check`: all checks passed). The verb test walks command groups against the live Typer app, so a made-up verb fails. The step test checks heading order and key words. The last-step test refuses any `kmctl` in that section. `kmctl decision accept N` matches the real signature (the record's number).
- r5 (judgment): ADR 0070 exists and is in the index. It supersedes 0029 in the repo's usual form: 0029 is now `deprecated`, with a dated Correction linking 0070, and its index line says superseded. It restates I1 (SessionStart is kmctl's only hook and never blocks). It says CI runs `kmctl check` alone and rejects failing on due pages because audits stay report-only (ADR 0005). The Depicts section was not edited, and every id in it still names a file or verb that exists (review_due.py and `kmctl review due` remain).
- r6 (judgment): I read the explainer as someone new to kmctl. It says what `docs/` and `.okf/` are, defines a decision record when it first comes up, and gives each step in the order it happens, each with a clear action or "you do nothing". It uses GitHub's own term "ready for review" and tells you to go back to step 3 if a draft blocks. The last step says to ask your agent, names no command, and gives an example of when to do it. I found no jargon that a plain word would replace and no step a new user could not act on.
- Builder's points: (1) Writing ADR 0070 as `stable` matches how the sibling ADRs 0067 to 0069 from the same epic were written. The I1 citations in the manifesto, overview and summary now point to 0070; f1 is the one that was missed. (2) Deleting the two test_summary tests is right because the "made due" section is gone. The no-fetch base path is still covered by `test_script_passes_base_to_check_on_a_pull_request`: there is no origin remote, origin/main is set with update-ref, and `--base` still runs, as the kmctl mv line shows. (3) The `::error` line now names only kmctl check, and `test_script_prints_error_line_when_check_fails` still covers it. (4) Confirmed: both fetches stay, and r2's tests assert them.
- No checklist lines were printed for this round.

## Findings

- f1 (docs, non-blocking): `.claude/rules/cli-version-floor.md:11` says the one hook "never blocks (ADR 0029, invariant I1 ...)". ADR 0029 is now deprecated, and ADR 0070 holds its one-hook rule. The change moved this citation to 0070 everywhere else: the manifesto, overview and summary. The rule is repo-local, not installed from apm.yml, so it can be edited here. Fix: change 0029 to 0070 on that line. The Antigravity rules regenerate from the Claude ones in pre-commit.

## Notes

Gate stamp from the worktree: lint, format, tests, integration and eval rows r1 to r4 all pass; "stamp green: 5b7e32f6cf72678185cc1b759b8d20dfc1c6e412fcac80006ac68eb3491b1efb", the same tree the builder reported.

The sibling ticket kmctl-decision-bar also edits briefing.py and the okf-bundle rule. That is a merge concern and not part of this verdict.
