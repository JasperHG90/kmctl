---
type: verdict
title: 'Verdict: docs-start-here plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of docs-start-here: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-01T11:04:08+00:00'
slug: docs-start-here
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works: `kmctl check` already polices pages at the `docs/` root,
the layout rule allows them, and the draft's claims match current main. One
fact is wrong. The plan's touches leave out `packages/kmctl/README.md`, and an
existing test requires that README to link every kmctl page in `docs/`,
including root-level ones. As planned, the build would fail `just test`. This
needs a revision, not a rethink.

## Checked

- Layout: `.claude/rules/docs-layout.md` (index-tracks-the-folder) says
  `docs/README.md` "lists any page outside the four folders", so the rule
  expects root pages. The split-on-mixed-intents constraint covers pages filed
  in the Diataxis folders. A landing page that links down to them does not
  break it.
- Index: `check_docs` (packages/kmctl/src/kmctl/checks.py:592) collects every
  page outside the Diataxis folders (`others`) and runs `_check_index` against
  `docs/README.md`. A root page that README does not list fails `kmctl check`.
  The plan's link from `docs/README.md` meets this. `_check_front_matter`
  accepts the draft's description, stale_after and sources.
- Draft claims against main: the CLI verbs (`update`, `doctor`, `accept`) exist
  (`kmctl --help`). The install line uses the post-v0.12.2 `#subdirectory`
  form, which `test_install_subdirectory_follows_the_cutoff_on_every_install_line`
  needs. The MCP server names `bundle` and `kmctl` match
  install-kmctl-with-apm.md. The briefing's ROUTING tells the agent where notes
  live and that it writes draft decisions unasked. Draft and ready behaviour
  matches action/knowledge-ci.sh (fail-when-ready, `--no-drafts` only when the
  pull request is ready, `--base` so drafts already on main never fail) and
  action.yml (suggest skips draft pull requests). The TODO/TBD/FIXME and
  empty-section guard is in `accept.unfilled` and `check_unfilled_decisions`.
  The draft restates the existing explainer, docs/explanation/what-you-do-and-when.md.
- Tests that walk `docs/`: test_docs.py (README links every page, install-line
  cutoff, the kmaudit pin copy), test_doctor.py:991 (no "plugin status"), and
  scripts/release_paths.py (a root page goes to kmctl's release notes). Only
  the README-links test breaks.
- 2.0 facts: P1, G1 and O1 match the prose. O1 is a behaviour that ships
  alone. The only gap is p1's touches.

## Findings

- p1: test_readme_install_and_links fails unless packages/kmctl/README.md links
  docs/start-here.md, and the plan's touches and prose do not include that
  file. The r1 command runs `kmctl check` but not the test suite, so the eval
  would not catch this; the gate would.

## Notes

Not findings, for the build to handle: step 6 of the draft leaves out that
the workflow's `pull_request` types need `ready_for_review` for the ready
behaviour the table describes. It links the how-to that has this, but a reader
who copies only the summary misses it. The draft runs close to 800 words.
