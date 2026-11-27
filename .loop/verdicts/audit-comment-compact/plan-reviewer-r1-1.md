---
type: verdict
title: 'Verdict: audit-comment-compact plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of audit-comment-compact: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-27T16:03:05+00:00'
slug: audit-comment-compact
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach holds. Spike 4 reproduces the layout the plan takes and keeps the visible part of all five live reports between 524 and 2,594 bytes. Spikes 1 and 2 show hard caps would send most reports back, and the plan uses none. The cherry-pick risk is small: action/, tests/test_agent.py and both ADRs on main differ from PR #83's branch only in ADR 0060's status line, and that branch has PR #82, so `kmctl verify` takes repository-root paths and the renderer can print bare paths as ids. Four things need fixing before building. One correction is aimed at the wrong ADR. The plan does not say what the holds line means once the comment filters by severity. It misses a tutorial that quotes the old output. And r5's ADR 0057 check cannot fail.

## Checked

- Spikes 1-4: README outcomes, stdout, run.json, and spike 4's script. It splits the summary at the first sentence, names pages by short name, and takes the holds from `subject.split(" ")[0]` for subjects not in the finding paths. Its holds line includes a stand-in `kmctl verify ...`, so the 3,000-byte figure leaves only a little room for the real id list. The plan's renderer prints paths, which are longer than spike 4's short names. That fits under the 3,000 bytes, and r1 checks it on the fixture.
- action/agent.py: render(), write_report(), publish_comment() and publish(). publish() renders from report.json and filters into `over` only to decide whether to post. render() still prints every finding (lines 540-573, 851-853).
- Run 46024647635's report.json: the five findings, their claims and fixes, and the two checked subjects that carry '(added: ...)' notes.
- ADR 0057 and 0060 on main and on origin/pr-reread-only, the docs and architecture pages that mention min_severity or the report layout, and PR #82's plan for the id forms verify accepts.

## Findings

- p1: the run's pinned-prompt finding cites ADR 0057:55-56, and its fix is a Correction to ADR 0057. ADR 0060:60 says the same thing, so fixing both is right. Correcting only 0060 leaves the claim the run found.
- p2: under the threshold, the holds line either offers a verify command for a page the agent found wrong, or disagrees with the counts. Both make the comment mean something else. Write the rule into O2 and test it in r4: a low finding on a page, publish at medium, and that page is in neither the bullets nor the holds line.
- p3: add the tutorial to O1's touches. Step 3's empty-report output and step 6's walk through the report both change.
- p4: grep 0057's last Correction for a phrase only the true statement has, and 0060's for the docs-pages half.

## Notes

- report.md: the plan says report.md keeps the layout "since it is what publish posts". That is not so: publish renders again from report.json. Sharing the layout is still right, because the step summary and the artifact are what a person opens next. But report.md has no threshold, so render() needs a min_severity argument that defaults to listing everything, and only publish passes the input.
- Bare paths: the fixture's subjects carry notes, so r1 and r2 already make the renderer cope with old reports. Taking the first whitespace token works for this repository. Only treat it as a page when it is under .okf/ or docs/ and ends in .md, because the Checked.subject description still allows "concept or file", and verify refuses an unknown id. Change that Field description along with the prompt. Also tell the prompt where the reason an added page is in scope now goes (`against`), because the prompt asks for it "in its checked entry".
- Replacement path: when nothing is at or above the threshold and an earlier comment exists, publish posts the fixed "found nothing" line without calling render(). That is fine, but it will not say how many findings it left out. Decide whether it should.
- publish_comment still writes `## {args.title}` under the mark. The mark alone finds the comment, so r1's "no ## heading" is about render() only. Say so, or drop the heading too.
- Empty report and an all-hold report (no findings, or no checked pages) need a sensible render, with no empty holds line or bare `kmctl verify`. Tutorial step 3 shows the empty case.
