---
type: verdict
title: 'Verdict: decision-record-template reviewer round 2'
description: 'reviewer verdict for round 2 of decision-record-template: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-04T09:38:37+00:00'
slug: decision-record-template
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

The whole change matches the re-signed plan. Context has a Who this affects subsection that accept requires, and SUBSECTIONS drives both the skeleton and unfilled(). The Decision comment lists what, why and why over the alternatives, then requirements as bullets. The caps are 500 and 700, with the section guidance at 100, 150, 200 and 50 words. ADR 0083 follows the template. All five round-1 findings are fixed. Two new non-blocking findings: the init and tutorial examples write requirements as prose, not bullets, and the r2 test does not check the order of the three parts.

## Checked

- Gates: I ran `loopctl gate stamp` from the worktree. Every gate and row passed (lint, format, tests, integration, r1, r2, r3, r4, r5, r9, r10, r8): "stamp green: a0f0a42042265b37fe439f464ab48b07d221cc5639ab5264a26d2c191e0297ea".
- I read the full diff against main again: kinds.py, accept.py, concepts.py, checks.py, scaffold.py, __init__.py, mv.py, okf.py, the docs, the four rule copies (byte-identical in the decision part), the manifesto I4 edit, AGENTS.md, and ADR 0073 and 0083.
- unfilled(): Context is judged on its own text and also on Who this affects. Only Consequences is excused when it has subsections. Older three-section records still pass because a missing section is not judged.
- r1: the heading list now includes ### Who this affects, and each comment's position is checked. r3: test_unfilled_names_each_empty_section_of_the_template names Who this affects, and the judges-by-subsections test fills it in and then accepts. r4: 450 and 500 words pass, 550 words warns naming 500, 750 words warns naming 700, and the Supersedes and Corrections words are not counted. r5: the schema states Who this affects, 500/700 and the key words. r9: TEMPLATE includes Who this affects, unfilled() of ADR 0001 is empty, and the duty text names the 500-word aim in init output and in AGENTS.md (CLAUDE.md is a symlink again). r10: the root and outside cases fail with "is not a concept inside .okf/". r2: see f7.
- r6 (judgment): the rule copies, decision-records.md, commands.md, the how-to, the tutorial, _CUT and the check help all state the new shape, the 500 target and the key words. A grep finds no 200/400 cap, no 700/1000 target and no "30 seconds" left. The one contradiction is the requirement style in the tutorial sample (f6). Passes otherwise.
- r7 (judgment): ADR 0083 is a draft in the template, with Context, Who this affects, the three-part Decision followed by requirement bullets in bold key words, the three Consequences subsections and Revisit when. It names `related` as a kmctl extension under I4, its related entries resolve, and its Supersedes section replaces part of 0073. The only change to 0073 is the dated Corrections line that supersede.py writes. Passes.
- Checklist test-output-colour: yes. No changed test matches CLI help or styled error text. They compare --json findings, unfilled() lists, ConceptError text and file contents (test_check.py, test_decision_accept.py, test_new_concept.py, test_init.py, test_mv.py).
- Checklist cleanup-outside-tmp: yes. The new and changed tests write only under tmp_path. None touches HOME, the uv cache or the system temp folder.

## Findings

- f1 resolved: CLAUDE.md is a symlink to AGENTS.md again, and git status no longer lists it.
- f2 resolved: commands.md (decision-unfilled paragraph) and mcp-tools.md (accept refusal) now name Revisit when and the template subsections.
- f3 resolved: the accept.py and checks.py docstrings name Context, Decision, Consequences and Revisit when, plus the subsections, and no longer mention Related work.
- f4 resolved: check_related resolves the target and fails `.okf/` itself and anything outside it. The "root" and "outside" cases in test_related_entries_must_exist cover this.
- f5 resolved: the tutorial skeleton shows a comment under every section and subsection.
- f6: the Decision comment and the rule say "Then each requirement as its own bullet". FIRST_BODY (scaffold.py:126) puts its **MUST** and **SHOULD** in one paragraph, and the tutorial sample (get-started-with-kmctl.md:184) puts its **MUST** in a sentence. Turn each requirement into a `- ` bullet in both places. ADR 0083 already does this.
- f7: test_new_decision_template_has_a_comment_per_section checks each of the three parts with `in`. Add an index-order check so a reordered comment fails r2.
