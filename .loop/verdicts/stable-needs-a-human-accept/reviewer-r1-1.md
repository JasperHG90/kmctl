---
type: verdict
title: 'Verdict: stable-needs-a-human-accept reviewer round 1'
description: 'reviewer verdict for round 1 of stable-needs-a-human-accept: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-04T15:44:35+00:00'
slug: stable-needs-a-human-accept
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The core change works. check_drafts fails an added unaccepted record and leaves base records and renames alone. accept and accepted_text add the human entry and keep any status that is not draft, with draft bytes unchanged. The MCP refusal and cancel messages give the chat-gated CLI fallback. new and init write drafts. The gates are green on the same tree. One path still judges an old record. The suggest job decides "added" by file name, not rename-aware, so a pull request that renames an old stable record with no person named gets a comment calling it a draft that this pull request adds and asking its author to accept it. That breaks the plan's rule that records already on the base are never judged, so it blocks. Two agent-facing surfaces the plan names were left stale, and so was one user doc.

## Checked

- `loopctl gate stamp` from the worktree: lint, format, tests (2212 passed), integration (19 passed) and rows r1 to r8 all pass; "stamp green: cea7ac6de561e2034879c080dd346649b8dffebfe2c5d98cf8c80b8777f535b7", the fingerprint in the briefing.
- I read the full diff of accept.py, verified.py, checks.py, concepts.py, mcp_server.py, briefing.py, scaffold.py, __init__.py, action/agent.py and action.yml, plus the context around added_files (rename-aware with `-M --diff-filter=A`, None outside git, so records outside git are never judged unaccepted), _rel, run_checks (check_drafts only under no_drafts) and the suggest loop.
- Rows: r1 tests check the exact bytes for stable and deprecated, that the status stays, that an agent entry does not count, and that a human entry is refused. Draft bytes are pinned by existing tests in the full suite. r2 tests cover added-with-base, a human entry, a renamed base record, the no-base case and the message text. r3 applies the suggestion and compares it with accepted_text, and checks the body does not say "is a draft decision". r4 checks both messages and all four rule copies (I diffed the bodies: identical; hash re-pinned). r5 covers the rule, briefing, instructions, check help and message. r8 drives the MCP `new` tool with and without draft, and init. r6 is kmctl check plus strict OKF validation.
- I ran my own probe (/tmp/claude-1000/s/902321181474/scratchpad/probe/probe_rename.py): with a base holding stable 0002 with no person named and a branch that runs kmctl mv on it, suggest posts the file comment "is a draft decision this pull request adds" (f1).
- Default-draft callers: new_concept is called only by the MCP tool and scaffold. Tests that meant stable now pass draft=False or accept 0001. An explicit draft=false on a doc is now refused, which is harmless.
- Briefing: ROUTING estimates 293 tokens, and the full briefing JSON about 434, under TOKEN_BUDGET 500. The worst-case tests pass.
- ADR 0084: it follows DECISION_GUIDE (Context with Who this affects, Decision with what/why/alternatives and bold RFC 2119 bullets, the three Consequences subsections with both risks the row names, Revisit when, and a tool-written Supersedes). It is a draft. ADR 0074 changed only by the Corrections line.
- checklist test-output-colour (draft): yes. The one new test that matches CLI help, test_draft_message_push_a_draft_accepted_on_the_pull_request in packages/kmctl/tests/test_check.py, strips it with plain(). The other new matches are on --json findings, ConceptError text, MCP tool text, or kmctl check finding lines, which __init__.py prints with no colour (no secho or style).
- checklist workflow-input-injection (draft): yes. action.yml changed only two input description strings. No run: script or env: line changed, and no new ${{ }} reaches a script.
- checklist cleanup-outside-tmp (draft): yes. The new tests in tests/test_agent.py, packages/kmctl/tests/test_check.py, test_decision_accept.py, test_init.py and test_new_concept.py write only under tmp_path or pr_repo (built in tmp_path). The suggest change in action/agent.py creates no files.
- Docs: checked commands.md, mcp-tools.md, decision-records.md, the how-to and explanation pages, the README and overview.md against the code. They agree, except for start-here.md and the install how-to (f3).

## Findings

- f1 (bug, blocking): action/agent.py:2132 sets `unaccepted` from `Path(path).name not in on_base`. diff_ranges uses `--find-renames`, so a renamed record appears under its new name, which is not on the base. For a pure rename the accept lines are not in any hunk, so the `name not in on_base` branch posts file_comment_body, which says the record is "a draft decision this pull request adds" and invites the author to accept a choice they did not make. check_drafts gets this right through added_files. Fix: decide added-ness in suggest the same rename-aware way, for example with `git diff --diff-filter=A` from the fork, and add a suggest test for a renamed base record.
- f2 (missing, not blocking): the plan names the `check` and `decisions` tool descriptions and lists decisions.py in O4. mcp_server.py's `no_drafts` Field still says "Also fail on each draft decision", although docs/reference/mcp-tools.md now documents the unaccepted case for that same input. decisions.py accept_routes, which an agent reads for each open draft, still says "Claude Code shows one; Antigravity cannot" (false for Claude Code in VS Code, the case behind this ticket) and lists only "the person runs kmctl accept N in a terminal", with no chat-gated agent fallback. A plain text fix is enough.
- f3 (docs, not blocking): docs/start-here.md:79 says the agent opens a dialog in Claude Code and that in Antigravity you run kmctl accept N in a terminal. Both are now incomplete or false (VS Code shows no dialog, and the agent may run it after a yes in chat). docs/how-to/install-the-plugin-and-the-ci-action.md, listed under O2, still describes the draft check and suggest job as draft-only.
- f4 (nit, not blocking): unfilled_body (action/agent.py:1862) calls any record it comments on "a draft decision". An added unaccepted stable record that is not filled in now reaches it.

## Notes

The dispatch briefing did not list the three checklist entries; I read them from .loop/config.toml after loopctl named them.
