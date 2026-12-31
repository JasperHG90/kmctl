---
type: verdict
title: 'Verdict: kmctl-cut-ceremony reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-cut-ceremony: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T16:55:46+00:00'
slug: kmctl-cut-ceremony
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan says. `kmctl verify` is gone. `review due` compares every page with its own last commit and ignores `verified`. The summary's `concepts changed` reason has moved to `kmctl check`. `decision accept` writes `status: stable` and one `verified` entry through `kmctl.accept.accept`, and `--by` defaults to the gh login. I re-ran the gates and got green, stamp fd339353, which matches the builder's. Two stale lines remain in docs, neither of which needs another review: one diagram edge, and one clause in the docs-layout rule. Label: fix.

## Checked

- Gates: I ran `loopctl gate stamp` from the worktree. Lint, format, tests, integration and eval rows r1 to r6 all passed: `stamp green: fd339353af871b0c0b89e849f829ec37a50f490e9fc4f7748343076f14f8f327`. I also ran each row command by hand, and all passed.
- r1: `test_help_lists_no_verify_verb` checks the plain `--help` text for the word `verify`, checks VERBS, and checks that `kmctl verify` exits non-zero. test_verified.py checks the three names in kmctl.verified, that the verify module is gone (`ModuleNotFoundError`), and, by walking the AST, that no source imports kmctl.verify. Each `fails_when` clause has an assertion.
- r2: test_review_due.py covers each clause. A page with no verified entry is not due (concept, concept with sources, docs page). A page with an old verified entry and a changed source is due, and an edit clears it (concept and docs). Nothing is listed as `edited after verification`. An uncommitted edit does not clear a page. The baseline follows commit order even when dates disagree. Squash, rebase and merge landings work. `--base` lists only the branch's pages, an edit on the branch clears a page, and a bad base exits 2. The `Next:` line has no `verify`.
- r3: the summary is never listed as `concepts changed`, with or without `--base`, even with a committed and an uncommitted concept change. It is listed for `stale_after passed` and for a changed source.
- r4: accept changes exactly the status line and appends the ENTRY lines; the test compares the whole file byte for byte. The time is cut to the second. A hand-kept log is left alone, and no log file is created. A bad `by` (3 forms) and a non-draft are refused, and the file is unchanged. A fake `gh` on PATH sets the default `by`, and when `gh` fails the command refuses with the `--by` fix. Check and strict OKF validation pass.
- r5: the SHIPPED grep test parametrizes over both rule copies, the skills, briefing.py, knowledge-ci.sh, prompt.md and agent.py. The briefing test asserts the new rule name and wording, and the token budget test passes.
- r6: the grep over docs/ and the README is clean, test_docs passes, and `kmctl check` passes. In the commands reference, `review due` and `decision accept` now say what the code does.
- r7 (judgment): I read ADRs 0067 and 0068. 0067 supersedes 0006, 0023, 0055 and 0059, and says trust comes from review due and that the briefing rule follows it. 0068 supersedes 0050 and 0052, and restates what stays of 0050 (only a person accepts, `--no-drafts`, the `drafts` input). Each has a short Context, one "We chose X over Y because Z" sentence and three bullets, and both read plainly. The manifesto's verb list drops verify and adds accept. The summary drops verify and the "Many concepts lack a verified entry" line. In the overview diagram, verifyPy became acceptPy, and every Depicts module exists. Apart from f1, r7 holds.
- Code read in full: accept.py, verified.py, review_due.py, and the changed parts of `__init__.py`, summary.py, briefing.py, kinds.py, pages.py, agent.py, knowledge-ci.sh and prompt.md. In `accept`, `text[4:end]` assumes the `---\n` opening that front_matter has already checked. `with_entry` handles the none, block-list, flow-list and single-mapping forms, keeps a comment, and refuses any other form. `gh_person` returns None on OSError and on a non-zero exit.
- A repository-wide grep for `kmctl verify`, `verify.py`, `unverified`, `edited after verification` and `concepts changed`: the only hits outside superseded ADRs, .loop and history are the deliberate ones (ADR 0067/0068 context, `check`'s summary reason, the tests' negative asserts, an old agent-report fixture).
- Builder deviations:
  1. Testing the reason kinds instead of the 5 ids is right. The list moves with every commit that touches a source, and this diff touches many.
  2. review_due not importing verified is right, since it reads no verified entry. r1's `fails_when` only needs the three names in kmctl.verified.
  3. The rename to `due-is-a-lead` is fine, and ADR 0067 records it. ADRs 0002 and 0011 still name the old rule as history.
  4. That an edit is needed to clear a page follows from the maintainer's intent, and ADR 0067 states it as a consequence.
  5. Keeping `verified` allowed on docs pages is fine. The wording around it is f2.
  6. The extra lines are each a sentence that would otherwise be false (summary ack help and docs, the kinds.py summary text, `--source` help, the pages.py docstring, the sample CI output).

## Findings

- f1 (docs, non-blocking): line 148 of `.okf/architecture/overview.md` still draws `reviewDue & checks & briefing -- "changed_concepts" --> summaryPy`. review_due.py no longer imports summary, so drop reviewDue from that edge. This is the diagrams-stay-current rule's concern. A plain edit fixes it.
- f2 (docs, non-blocking): the docs-layout `docs-front-matter` constraint (Claude rule plus the Claude and Antigravity copies) still describes `verified` as added "once someone has checked it against the code". That is the per-page check ADR 0067 removed, and it contradicts the okf-bundle Trust paragraph. Reword it, for example: `verified` may be kept but plays no part in review due. Then update the hash pin in test_apm_package.py.

## Notes

The land-time merge with kmctl-okf-indexes, on the okf-bundle rule and its hash pin, is expected and not a finding.
