---
type: verdict
title: 'Verdict: strip-adr-template-comments reviewer round 1'
description: 'reviewer verdict for round 1 of strip-adr-template-comments: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-07T11:35:46+00:00'
slug: strip-adr-template-comments
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan and the operator's scope ask. `accepted_text` now removes every HTML comment outside code through `without_comments`, so the CLI, the MCP tool and the CI suggestion all write the same bytes. `check_decision_comments` fails a non-draft record that a change adds when it still holds a comment, and names the line. Drafts and records already merged are left alone. The gates are green. The two findings are small and do not block.

## Checked

- gate_stamp strip-adr-template-comments: green, fingerprint 9e98d913. lint, format, tests and integration all passed; rows r1 (4 tests), r2 (86), r3 (36), r4 (5) and r5 (5 tests plus `kmctl check` on the repo) all passed.
- I read the whole diff: accept.py (`_split_body`, `_code_mask`, `comment_lines`, `without_comments`, the `_without_code` change from emptying a line to blanking it), checks.py (the new check is wired into `run_checks`), the docstrings in `__init__` and mcp_server, helpers.fill, and the three test files.
- The `_without_code` change keeps each line's length so comment offsets line up. `unfilled` uses the masked rows only to find headings and placeholders, so a line of spaces acts the same as an empty one.
- Edge cases I ran by hand against `without_comments` and `comment_lines`: a comment inside a line, two comments on one line, a multi-line comment, a comment straight after the front matter, a comment at EOF with no newline, a comment between list items, and a backtick inside a comment. Each removed the right text and left no doubled blank line. The one exception is the leading-space nit in f2. A comment in an indented (4-space) code block is removed, but the settled scope names only code spans and fenced code, so this is not a finding.
- Rows: r1's tests assert that no comment is left, that comments in a span and in a fence stay, the inline cut, and CRLF. The exact-body test sits in the same file but outside r1's -k filter (f1). r2 covers the MCP tool and the existing accept tests. r3's new test applies the one suggestion and compares it with `accepted_text`, with no comment left. The fallback test asserts a file comment that names `kmctl accept 2` and holds no suggestion block. The `_quoted` changes in two older suggest tests narrow their asserts to the quoted decision. That is correct, because the suggestion block now holds the body. r4 asserts the exact `[(file, line)]`. r5 covers a draft, a record already on the base, and a comment found only in code.
- r6 (judgment): docs/reference/commands.md, in both the check section and the accept section, and docs/reference/decision-records.md say that accept removes HTML comments outside code and that check `decision-comment` fails an added non-draft record. They also say that drafts and merged records are exempt, and they describe the CI fallback that names `kmctl accept N`. All of this matches the code. It also covers the `new` tool with `draft: false` (a record written stable fails), which is consistent with the settled scope.
- checklist test-output-colour: yes. No new test matches CLI help or error text. test_check reads `--json` findings, and the accept and agent tests check file bytes, exit codes and PR comment bodies.
- checklist cleanup-outside-tmp: yes. The new tests write only under tmp_path, with gh stubbed into tmp_path and monkeypatch undoing env changes. Nothing is created in HOME, the uv cache or the system temp folder.

## Findings

- f1 (test-strength, not blocking): r1's fails_when includes "any other body line changes", but `-k html_comment` selects no test that checks the full body. The exact-bytes test exists, but only r2's command runs it. Renaming that test to include html_comment, or adding an equality assert to test_accept_removes_every_html_comment_new_wrote, would close the gap.
- f2 (nit, not blocking): `without_comments` cuts the space before an inline comment but not the one after, so `<!-- x --> bar` becomes ` bar`. Markdown drops the leading space when it renders, but the docstring promises one of the spaces around the comment goes. Either cut the space after when there is none before, or reword the docstring.

## Notes

The plan's O2 lists action/agent.py under touches, but it needed no change. The spike showed that the existing suggestion path carries the removals, and the new r3 tests confirm it.
