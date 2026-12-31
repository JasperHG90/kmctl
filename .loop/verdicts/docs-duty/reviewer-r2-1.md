---
type: verdict
title: 'Verdict: docs-duty reviewer round 2'
description: 'reviewer verdict for round 2 of docs-duty: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-06T16:56:05+00:00'
slug: docs-duty
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

This is round 2, on the same staged tree I reviewed in round 1. The diff stat is unchanged: 24 files, 575 insertions and 32 deletions. ADRs 0086 and 0087 are stable with the operator's verified entry. The change does what the plan asks. Duty 4 of the block, init's docs/README.md and Next line, the briefing's Verbs and setup lines, the write-docs skill, both docs-layout rule copies and the MCP server instructions all name the user-facing trigger and `new` kind `doc`. `kmctl check` warns with `docs-empty` and exits 0 on a grown bundle with no Diataxis page. The briefing and check read one function, `docs_index.docs_unstarted`. Pass.

## Checked

- Gates: I ran `gate_stamp docs-duty` myself. It came back green (fingerprint f0f90063...): lint, format, tests and integration pass, and rows r1-r8 and r10 pass (r10 ran 2217 tests).
- Code read in the diff: scaffold.py, __init__.py, briefing.py (`metadata.summary` preferred, `Setup.docs_unstarted`, `DOCS_NOTE`), docs_index.py (`_grown_past_init`, `loose_pages`, `docs_unstarted`), checks.py (`check_docs_started` is a warning, added to `run_checks`) and mcp_server.py.
- Eval rows against their tests:
  - r1: `test_init_block_makes_docs_a_docs_duty` splits out duty 4 and asserts each cue, the four folders, kind doc, the skill, the exemption, and that "may carry" is gone.
  - r2: asserts the README's trigger and tool and the Next line.
  - r3: asserts the Verbs line, that the write-docs line does not end in '...', the `metadata.summary` preference and the worst-case token budget.
  - r4: parametrized over grown, fresh and with-page, on both the text line and `--json`.
  - r5: checks the proactive trigger comes first and that a proactive eval exists with no docs request.
  - r6: checks both rule copies for both failures, with the OLD_RULES hash bumped.
  - r7: checks the instructions phrase.
  - r8: three warn shapes, each with exit 0 and `--strict` exit 1, plus silence on a fresh init and with one Diataxis page.
- My own run: in a scratch grown bundle the briefing showed the docs note at 476 of 500 tokens, and `kmctl check` printed docs-empty and exited 0.
- r9 (judgement): yes.
  - ADRs 0086 and 0087 are present and accepted. 0087 says `--strict` fails on the warning.
  - ADR 0027 has its dated Corrections line.
  - docs/reference/commands.md and docs/explanation/what-you-do-and-when.md are updated, and the summary cites both ADRs.
  - AGENTS.md carries the new block, and CLAUDE.md is a symlink to it. Dropping `.agents/rules/` is correct, because `harnesses_found` returns only claude for this repo.
  - `kmctl check` passes in the worktree.
- The action does not run `--strict`, so downstream CI does not start failing because of the new warning.
- checklist test-output-colour: yes. No new test matches help or error text. The tests match plain `typer.echo` output or `--json`. I looked at every new test.
- checklist cleanup-outside-tmp: yes. Every new test writes only under tmp_path. The briefing fixture points HOME and CLAUDE_CONFIG_DIR into tmp_path.

## Findings

None.

## Notes

- One line of the Verbs text in `briefing.py` runs to about 100 characters, where the rest wraps at about 78. This is cosmetic only.
- A hand-kept `.okf/log.md` counts as growth for `docs_unstarted`. That is acceptable for a warning.
- The worst-case briefing sits at 476 of 500 tokens.
