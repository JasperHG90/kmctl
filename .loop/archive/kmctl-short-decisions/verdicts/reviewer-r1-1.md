---
type: verdict
title: 'Verdict: kmctl-short-decisions reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-short-decisions: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T21:27:17+00:00'
slug: kmctl-short-decisions
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. New decision records get the short shape with a comment per section, the okf-bundle rule copies carry the plain-language rule, and `kmctl check` caps body and description length only on records a change adds. Corrections move to one `## Corrections` section of dated lines, and old dated headings still pass. An existing long record never gets a length finding on a pull request: with `--base`, only files `git diff --diff-filter=A` lists since the merge base count, renames are excluded by `-M`, and a missing merge base exits 2 rather than treating every record as new. I found nothing that blocks.

## Checked

- Gates, re-run by me with `loopctl gate stamp` from the worktree: lint, format, tests and integration pass, eval rows r1 to r8 and r10 pass, `stamp green: 03852b415348600a452c4dc608aa9bcf3b3401ed7eca2409d615caa3d08923aa`.
- Read the diff against HEAD (866b834a) and the changed source in full: `checks.py` (`decision_words`, `_length_finding`, `check_decision_lengths`, `_fork_of`, the `run_checks` wiring), `review_due.py` `added_files`, `kinds.py` (`PLAIN_RULE`, `DECISION_GUIDE`, caps, decision `detail` and `then`), `concepts.py` `_body`, `scaffold.py` (`FIRST_BODY`, the block, `_write_first_decision`'s split on the first comment), `__init__.py` help, and `action/knowledge-ci.sh`.
- The operator's requirement (no PR blocked on an EXISTING long record): `kmctl check --base main --json` and `kmctl check --json` in the worktree both print `[]`, though 64 records run over 400 words. Traced the scenarios: accept, supersede, Correction, body or description edit are M, not A; `kmctl mv` uses `git mv`, so its rename is staged and `-M` drops it; the CI script unshallows and passes `--base` on every pull request, and a missing merge base exits 2 with the fetch fix rather than flagging every record; a push gets no `--base` and finds nothing committed. `--relative` with `git -C root` keeps paths relative to `--path`, matching `_rel`.
- Eval rows, by test: r1 asserts each section comment, the reason per "Also rejected" option, "do not write it by hand", and 200/400/25/40 in both the template and `kmctl schema decision`. r2 asserts `PLAIN_RULE` and the shape sentences in all three okf-bundle copies and in a freshly made template; the sync script checks the Antigravity copy. r3 asserts exact messages (count, cap, fix) and levels for 450/250 bodies and 45/30 descriptions. r4 covers all five edits on a 900-word base record, with and without `--base`, plus each counting case (Corrections, old Correction, Supersedes, comment excluded; Also rejected and Amended included, with exact counts). r5 covers untracked, staged, committed, edited and renamed records. r6 records the real argv through a wrapper and checks the resulting summary for four drafts modes, a push and an unreadable base. r7 runs init then check in a git repo and matches one "We chose ... over ... because ..." sentence in both the first decision and the tutorial. r10 checks the schema order and pattern, every surface's wording, old headings passing `--strict`, and that words under both optional sections never count. None of them pass when the behaviour is broken.
- r9 (judgment): I read `DECISION_GUIDE`, the `records-are-short-and-plain` constraint, `docs/reference/decision-records.md` and ADR 0073 as a newcomer would. They use short words and the active voice, and they do not hedge. ADR 0073 follows its own shape: three Context sentences, one "We chose" sentence, an Also rejected line and three bullets, with 196 counted words and a 20-word description. The first decision `kmctl init` writes is 154 words with a 20-word description. Pass.
- Consistency: searched for leftover "dated Correction section" and "## Correction, YYYY-MM-DD" fix wording. What remains describes older records, what `kmctl decision supersede` writes today, or accepted ADRs, which keep their text. The commands reference, `--base` help and exit codes now match the code, including exit 2 without `--no-drafts`.
- Builder's points: (1) confirmed, and `conftest.CORRECTION_FIX` drives the surface tests; (2) accepted, because the plan hands the `## Supersedes` writer to kmctl-mcp-server (its O9), see Notes; (3) correct and needed, because without a merge base every record would read as new; (4) holds only for a plain `mv`, since `kmctl mv` stages its rename with `git mv`; (5) correct, because ADR 0071 is accepted and keeps its text, and ADR 0073 names its form as rejected.

## Findings

None.

## Notes

- Until kmctl-mcp-server lands, the reference page, the schema `then` text and the template comment say the supersede tool writes a `## Supersedes` section. Today `kmctl decision supersede` still appends a bare `Supersedes [ADR N](...)` line to the new record, and a `## Correction, DATE` heading to the old one. The plan sequences this on purpose. It should not ship in a release before kmctl-mcp-server.
- `decision_words` finds the first `## Supersedes`/`## Corrections` heading before it strips comments. A reflowed template comment with a line that starts `## Corrections` would cut the count there. The comment comes last in the template, so this costs nothing today.
- During a conflicted merge of main, pre-commit (without `--base`) sees main's newly added files as added since HEAD. A record over 400 words that reached main before the caps existed could then stop that local commit. This never affects a pull request.
