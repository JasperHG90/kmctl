---
type: verdict
title: 'Verdict: kmctl-mcp-server reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-mcp-server: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T22:19:57+00:00'
slug: kmctl-mcp-server
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The server, the elicitation design, the APM declaration, the doctor checks,
the briefing, the docs and the normalization of ADRs 0066 to 0072 are solid.
I re-ran every eval row with a command and each passed. The tests behind the
rows assert what the rows' `fails_when` names. One blocking finding stays
open: `supersede`'s `part` cannot do the job O9 gives it (f1). There are two
small non-blocking findings, a regression in an unused module (f2) and a
confusing refusal message (f3). r8 is pending the operator's interactive
run, so I judged it pending, not failed.

## Checked

- Gates: `loopctl gate stamp` re-run from the worktree; result quoted under Notes.
- Eval rows, re-run from the worktree:
  - r1: 25 passed, then test_help -k mcp: 6 passed.
  - r2: 9 passed. r3: 7 passed. r4: 5 passed. r5: 268 passed.
  - r6: 8 passed, and `sync_antigravity_rules.py --check` exited 0.
  - r7: 5 passed, and `kmctl check` printed "all checks passed".
  - r9: 19 passed, and `kmctl check` passed.
- What the tests assert, against each row's `fails_when`:
  - The tool set is exact.
  - `new` matches the CLI byte for byte (tree compare) for all six kinds and a draft.
  - supersede, mv and check also match the CLI by tree compare.
  - All three handoff key cases and the empty key are covered.
  - The accept form's schema has `by` alone, with no boolean.
  - The accept tool's input schema has only `number` and `path`.
  - The written bytes equal `accepted_text`.
  - Decline and cancel leave the tree unchanged.
  - The no-capability refusal and the cancel message name `kmctl decision accept 2` and the suggestion, and the help-verb walk confirms the verb exists.
  - check_supersedes has tests for a broken link, a non-deprecated record and a bullet with no link.
  - `kmctl --help` is run in a fresh interpreter and imports no mcp module.
- Elicitation design (mcp_server.py, read in full):
  - `accept` uses `Resolve(_ask)` returning `Elicit`, never `ctx.elicit()`.
  - The capability check runs before anything else.
  - A missing record or a non-draft is refused before the dialog is asked.
  - The write happens only after `action == "accept"`.
  - The agent cannot pass an identity: the only `by` comes from the form's data.
  - Probe (my own script, scratchpad): I started the server in an empty folder and passed `path=` to a repository elsewhere. The resolver asked about the right record and wrote it, so the resolver gets the tool's `path` argument.
- supersede: read `_with_bullet`, `_sentence` and the new `check_supersedes`. I probed part on a deprecated record (refused) and on a stable record (deprecates all of it, and the index says superseded). That is f1.
- ADRs 0066 to 0072, from the diff:
  - Each lists what it supersedes only under `## Supersedes`.
  - Each keeps its reasons, taken from the old text: 0066's from its Rejected list, 0069 and 0070 from their "because" sentences.
  - 0071 supersedes nothing.
  - 0072's partial supersede of the deprecated 0050 uses the part form.
- APM and doctor:
  - The shared apm.yml declares `kmctl`, and the test ties it to `kmctl_mcp_server(v<version>)`.
  - No harness sub-package declares mcp.
  - `release.py set` rewrites the tag, and a test covers a refusal when the server is missing.
  - The doctor tests cover pass in both harnesses, missing in both, and a differing tag for claude.
  - I1: one SessionStart hook per harness, and the test confirms it.
- Briefing: `kmctl briefing` in the worktree estimates 453 tokens against a budget of 500, down from the plan's 456.
- Docs: reference page, explainer, how-tos, commands reference and README. Each says what the code does, and the Antigravity warnings are present.

## Findings

- f1 (blocking, contract): O9 says the `- The <part> of [ADR N](file)` form is "for a record already superseded", the ADR 0072/0050 case. `supersede()` refuses an old record that is already deprecated (supersede.py:154-160) whether or not `part` is given, so the tool cannot write the one bullet the normalization needed. On a stable record, `part` deprecates the whole record and the index marks it superseded. That is false for a partial replacement, and the builder flagged it (point 3). One fix that needs a second look:
  - With `part`, allow an old record that is already deprecated: write only the new record's bullet, or add a Corrections line, without changing status.
  - Then decide what `part` on a stable record does. Either refuse it with the fix, or keep deprecating and say so in the docs and the plan. check_supersedes requires the record to be deprecated, so the two must agree.
- f2 (non-blocking, bug): `history.py` passes both `input=` and `stdin=DEVNULL`, which subprocess.run rejects on every call. I confirmed this with a one-line run. Drop the added `stdin=` there.
- f3 (non-blocking, nit): a bad identity typed into the dialog comes back as accept.py's "--by ... is not a person" refusal. Give the field a pattern, or word the refusal for the dialog.

## Notes

Gate stamp (re-run by me): lint, format, tests and integration all pass; eval rows r1 to r7 and r9 pass; "stamp green: 4a2733f8e7cb7069cfd55acd426ec6c3529cae3d40034bebf167d406076c2e85".

The builder's points:

1. Pin at v0.18.0: this follows the plan. The test requires the tag to equal `version:`, and `release.py set` moves both. A user installs from a release tag, and this repository does not consume its own package, so the window before the release that ships this costs nothing. Acceptable.
2. CLI tail in the briefing: fine. The budget falls to 453. The Verbs block grew from four to five lines, but the plan's concern was the token budget, and that improved.
3. Part deprecates the old record: this is f1.
4. ADR 0068's dated Correction became `## Corrections`: acceptable inside the normalization the operator ordered, and it keeps Supersedes before Corrections.
5. CLI default reason "the new record replaces it": fine. The help text and commands.md say so and say how to edit it.
6. All tests in test_mcp_server.py: fine. The eval commands point there, not at the plan's test_mcp.py and test_decisions.py.
7. Record 0074: correct, the next free number.
8. test_check adjustments and the okf-bundle hash: justified. The old-heading test now needs a deprecated 0001 because check_supersedes holds the record to that, and the hash follows the rule text.
9. `stdin=DEVNULL`: right everywhere except history.py (f2).

r8: pending the operator's interactive Claude Code run, not judged failed.
