---
type: verdict
title: 'Verdict: decision-record-template reviewer round 1'
description: 'reviewer verdict for round 1 of decision-record-template: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-04T09:03:19+00:00'
slug: decision-record-template
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. The new tool writes the template with related: [], accept judges the Consequences subsections and Revisit when, decision-length warns at 700 and 1000, check related and mv's related rewrite work, init's ADR 0001 and the duty text use the new shape, and draft ADR 0083 supersedes the short shape of ADR 0073 through the supersede tool's Corrections line. All gates and eval rows pass. Five findings, none blocking: a symlink turned into a copy, two stale doc paragraphs, two docstrings that name a section that no longer exists, a loose path check and a tutorial nit.

## Checked

- Gates: I ran `loopctl gate stamp` from the worktree. Every gate and row passed (lint, format, tests, integration, r1, r2, r3, r4, r5, r8, r9, r10): "stamp green: a12609e1b779eca083652ac0de0c830f0247c27301eb01782ae8bfa34f598427".
- r1: test_new_decision_template_has_a_comment_per_section checks the exact list of ## and ### headings (so no Related work), each comment's place between its heading and the next one, related: [] in the front matter, and no `>` callout outside comments. It would fail on any break the row lists.
- r2: test_new_decision_rfc_2119_key_words_in_the_decision_comment checks RFC 2119, RFC 8174 and each bold key word in the Decision comment.
- r3: test_unfilled_template_judges_consequences_by_its_subsections names an empty Risks we accept and Revisit when, and then accepts the filled record. test_unfilled_names_each_empty_section_of_the_template checks that every empty part is named.
- r4: the decision_length tests cover 650 and 700 words (no finding), 750 (warns naming 700) and 1050 (warns naming 1000), each with exit 0. The 25-word description passes.
- r5 and r10: the schema tests check the sections, the caps text, the key words and the related property. test_related_entries_must_exist covers a real path, an empty list, a missing path, a path without a slash and a value that is not a list. The mv test covers block and flow style and quoted entries, and runs check afterwards.
- r9: the init tests check ADR 0001's headings, that unfilled() returns nothing, a **MUST**, and that the duty text appears in init's output and in this repo's AGENTS.md and CLAUDE.md.
- r6 (judgment): the four okf-bundle copies have the same records-follow-the-template constraint. decision-records.md, commands.md (length paragraph), the how-to, the tutorial, the schema detail, the _CUT fix text and the check help all state the template, the 700 target and the key words. A grep finds no 200/400 cap left outside accepted records. The decision-unfilled paragraphs in commands.md and mcp-tools.md were missed (f2). Passes apart from f2.
- r7 (judgment): ADR 0083 is a draft in the new template (590 body words, every section and subsection filled, bold key words). Its related field lists real paths, it names related as the second kmctl extension under I4, and its Supersedes bullet replaces part of 0073. The only change to 0073 is the dated Corrections line that supersede.py writes (line 178 format). Passes.
- Code I read: the accept.unfilled rewrite (### nesting, the parent lookup, how an older record without ### is judged), check_related, mv._related with _new_target for / paths, _front_matter and _body in concepts.py, the kinds.py constants, scaffold FIRST_BODY, and the manifesto I4 edit.
- Checklist test-output-colour: yes. No new or changed test matches CLI help or error text from styled output. The new tests compare --json findings, ConceptError text and files on disk (test_check.py, test_decision_accept.py, test_mv.py, test_init.py).
- Checklist cleanup-outside-tmp: yes. The new tests write only under tmp_path (git init, kmctl init, new_concept and mv on tmp repos). None touches HOME, the uv cache or the system temp folder.

## Findings

- f1: `git ls-tree main CLAUDE.md` shows mode 120000 pointing at AGENTS.md. In the worktree it is a 6367-byte regular file. Today it matches AGENTS.md byte for byte, so the tests pass, but the next edit to one file leaves the other stale. Fix: restore the symlink (`git checkout main -- CLAUDE.md` once AGENTS.md has the new duty text, which it already does).
- f2: docs/reference/commands.md lines 306-312 and docs/reference/mcp-tools.md line 101 still say decision-unfilled (and accept's refusal) catch an empty Context, Decision or Consequences section. They need Revisit when, plus the rule that a Consequences with ### subsections is judged by those subsections, as decision-records.md now says.
- f3: SECTIONS = KINDS["decision"].sections holds no "Related work", so unfilled never reports an empty one. The docstrings at accept.py:75 and checks.py:67 claim it does. Drop "## Related work" from both.
- f4: `check_related` tests `(root / ".okf" / entry.lstrip("/")).exists()`. "/" resolves to .okf/ itself and "/../AGENTS.md" to a file outside the bundle, and both pass. I confirmed this with a scratch repo. Resolve the path and require it to be inside .okf/ (and not .okf/ itself).
- f5: the tutorial skeleton block (lines 119-140) lists the ### headings with no comments, while kinds.py writes "What the team can now do...", and so on, under each one. Add the comments, or an ellipsis that shows they were left out.
