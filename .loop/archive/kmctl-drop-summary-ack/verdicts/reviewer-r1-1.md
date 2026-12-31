---
type: verdict
title: 'Verdict: kmctl-drop-summary-ack reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-drop-summary-ack: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T17:58:23+00:00'
slug: kmctl-drop-summary-ack
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan asks. `kmctl summary ack`, the `summary` group,
`.okf/.acks/`, the freshness warning, `--summary-current`, the briefing's
summary state and the action's `summary:` input are gone; the 500-word
warning stays. ADR 0069 supersedes 0027, 0048, 0054, 0056 and 0058 and
restates what of 0027 stays. Rules, the CLAUDE.md block, the CI prompt,
manifesto, overview, summary and docs no longer describe the ack. One text
claim is false: the `checked` field is said to be neither written nor read by
kmctl, but `kmctl mv` still rewrites it. That is a plain wording fix, so the
label is fix.

## Checked

- Gates: `loopctl gate stamp` re-run from the worktree; result quoted in Notes.
- Eval rows, re-run from the worktree:
  - r1 (`test_check.py -k summary`): 3 passed. The new tests commit a concept
    after `kmctl init` and edit one in the working tree, assert no `summary`
    finding and exit 0 under `--strict`; a 501-word body (499 words plus the
    `# Summary` heading) gives exactly one warning and fails `--strict`. That
    asserts the row's fails_when.
  - r2 (`test_help.py test_briefing.py -k summary`): 4 passed. The help test
    reads `kmctl --help` and `kmctl check --help`, checks VERBS has no
    `summary`, and that `summary ack` and `check --summary-current` fail. The
    briefing test adds a concept in a git repo and asserts no `summary` in the
    state line, the state keys or the JSON state.
  - r3 (`test_action.py -k summary`): 2 passed. One checks action.yml inputs
    and the script; the other runs knowledge-ci.sh on a ready PR branch that
    adds a practice and accepts a draft with the summary untouched, still
    passing `KMCTL_SUMMARY=fail`, and asserts exit 0 and no ack hint.
  - r4: `.okf/.acks` is absent; `tests/test_rules.py` and
    `test_apm_package.py -k 'summary or rules'`: 71 passed. SHIPPED covers
    both instruction copies, every .apm markdown file (skills), briefing.py,
    knowledge-ci.sh, prompt.md and agent.py; a separate test covers the
    CLAUDE.md block and the three okf-bundle copies. The okf-bundle hash in
    OLD_RULES moved with the text.
  - r5: the grep over docs/ and packages/kmctl/README.md finds nothing;
    `test_docs.py` 12 passed; `kmctl check` prints "all checks passed".
  - r6 (judgment): read ADR 0069 in full. Title is the decision; Context is
    two sentences; one "We chose ... over ... because" sentence; one "Also
    rejected" line; three bullets. The supersede paragraph names all five
    ADRs with a reason each and restates what of 0027 stays (the page, its
    place, four sections, the 500-word warning). The five ADRs are
    status deprecated with a Correction line pointing at 0069 and index
    entries marked "(superseded by ADR 0069)", the shape `kmctl decision
    supersede` writes. Manifesto verb list and I4, the overview diagram
    (summaryPy node, edges, verb table row removed, check and briefing rows)
    and the summary drop the ack. Every module and verb in the Depicts section
    resolves to an existing file or verb; `kmctl summary ack` is gone from it.
- Code read in full: summary.py, the checks.py summary check and run_checks,
  briefing.py State and render, __init__.py check options, kinds.py, okf.py,
  verified.py, scaffold.py block, mv.py's use of `summary._git` and `_checked`.
  A grep for `changed_concepts`, `outside_verify`, `VERIFY_FIELDS`,
  `summary_behind`, `KMCTL_SUMMARY`, `summary ack` and `.okf/.acks` outside
  ADRs, prototypes, the log and release notes finds nothing live.
- Builder deviations:
  1. Removing `outside_verify`, `VERIFY_FIELDS` and `okf.without`: correct;
     nothing else imports them, and `_block` stays for `with_entry`.
  2. Dropping the unknown `checked.against` id warning: correct, since the
     ack that kept the list is gone. The schema text claim it brings is f1.
  3. Removing the whole `summary` group: correct, `ack` was its only verb;
     `summary.py` keeps `SUMMARY`, `WORD_LIMIT`, `body_words` and `_git`
     (used by mv.py).
  4. tests/test_agent.py now asserts the prompt names no `summary ack`, and
     the overview's audit section drops ADR 0056: both match the change.
  5. ADRs 0028, 0029, 0060, 0067, the log and release notes keep the ack as
     history: right, they are records of what was true then.

## Findings

- f1 (docs, non-blocking): `kinds.py` says of `checked` "kmctl no longer
  writes or reads it (ADR 0069)" and manifesto I4 says kmctl "now neither
  writes nor reads" it, but `kmctl mv` still rewrites an old id to the new
  one in the summary's front-matter list (`mv.py` `_checked`, called when the
  page is `.okf/summary.md`), and `docs/reference/commands.md` step 4 of
  `kmctl mv` documents that write. I4 also cites ADR 0069 for "still allows",
  which ADR 0069 does not say. Fix the text to say only `kmctl mv` still
  rewrites ids in it, or drop that rewrite with its doc line; either is
  plain.

## Notes

- Gate stamp, re-run here: lint, format, tests and integration pass, eval rows r1 to r5 pass, "stamp green: 06b3f3857ef2ad14f2cb1f3ea32bbb8dd37c8723c4377cbd614875664df64d56", the same tree the builder stamped.
