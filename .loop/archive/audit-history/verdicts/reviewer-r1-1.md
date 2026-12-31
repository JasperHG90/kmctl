---
type: verdict
title: 'Verdict: audit-history reviewer round 1'
description: 'reviewer verdict for round 1 of audit-history: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-28T10:19:32+00:00'
slug: audit-history
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change meets the operator's ask. Every run that writes a report also writes `history/`, which holds every earlier report since the first audit comment. The agent gets only a digest of severity, title, page, commit and fixed titles, capped at 60 lines. Summaries, fixes and citations stay out of the digest. Both callers upload the whole `--out` folder, and `previous` runs `gh run download -n`, which pulls the whole artifact, `history/` included. I found two small, non-blocking issues: the staging folder is never removed, and the design overview's list of artifact contents leaves out `history/`.

## Checked

- Read the diff of action/agent.py (carry_history, history_digest, run's two report paths, render, the Report field), tests/test_agent.py, and both doc pages.
- Gates: the stamp was green at 5f3a1dff, and the briefing said not to rerun the whole stamp. I reran the history tests: `uv run pytest -q tests/test_agent.py -k "history or digest or trail"` gave 11 passed.
- r1: the test seeds 001 and 003 and expects 004-<prev8> holding the previous report, plus history_count 3. A renumbering or a dropped file fails it. Yes.
- r2: the first-run test asserts an empty history/ folder. The parametrized test covers three paths: the empty scope (the model is `_never`, so it fails if the agent path runs), no commit (named nocommit) and a commit gone. Yes.
- r3: the broken file is copied byte for byte, and `001-broken00` is absent from the prompt. Yes.
- r4: asserts each run's line, its finding line, its fixed line and the newest previous run (003). It also asserts that the summary text, the fix text and the citation are absent from the digest section. Leaking any of them fails it. Yes.
- r5: 25 runs of 3 lines each come to 75 lines. The test asserts at most 60 lines, run 025 kept and run 001 dropped, so dropping the newest run first would fail it. A single run of 101 lines is cut to exactly 60. Yes.
- r6: asserts the Trail line when history_count is set and no Trail line when it is 0. Yes.
- r7: both pages hold the text. The how-to's new paragraph matches the code.
- Leaks through the page field: the page is page_path(claim) cut at ':', which is the claim's first word, never its body. Titles and fixed titles are short by design.
- Name collisions: the new name is max+1 of the names that match HISTORY_NAME, and it matches that pattern itself, so it cannot overwrite a copied file. A file with an odd name is copied and kept but does not count toward the numbering. Sorting by name breaks past 999 runs; the spike puts 100 runs at 1.7 MB, so I let that pass.
- Failure after the agent (a timeout or a refusal) writes no history to --out. That is acceptable: the comment still links the last successful run, whose artifact holds the full trail, so the next run picks it up and nothing is lost.
- Upload and download: knowledge-audit.yml and action.yml upload `runner.temp/agent-report` as a folder. Note that upload-artifact drops an empty history/ on a first run, which is harmless: carry_history treats a missing source folder as empty.
- Trail line: "N earlier run(s), all in this run's artifact under history/" counts the files actually held, so it is accurate. Runs missing because a publish failed are outside the trail by the plan's own scope.

## Findings

- f1 (hardening, non-blocking): the `mkdtemp` staging folder in run() is never removed. CI runners are thrown away after each job, but local runs pile up copies of earlier reports in the system temp folder. A TemporaryDirectory context around the run, or `shutil.rmtree` after the copy, fixes it.
- f2 (docs, non-blocking): .okf/architecture/overview.md (around line 85 and line 377) and docs/how-to/install-the-plugin-and-the-ci-action.md:327 list the artifact's files without `history/`. Add it to both lists.

## Notes

The plan says O2 touches action/prompt.md, which did not change. The digest brings its own one-line instruction, and prompt.md says nothing that contradicts it.
