---
type: verdict
title: 'Verdict: kmctl-short-decisions plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of kmctl-short-decisions: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-30T13:12:06+00:00'
slug: kmctl-short-decisions
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach holds. The one listed risk, that the fixed shape cannot carry a real decision within the caps, is settled by spike:kmctl-short-decisions/1. Ten real records were rewritten into the shape. All ten fit 400 words (the longest is 234) and seven fit 200. Each Decision sentence kept the choice, one rejected option and the reason. The spike found one loss: the extra rejected options. The plan answers it with the optional "Also rejected" line. I found no unlisted risk that would break the plan. Three places where the facts and the prose disagree need fixing before plan.split reads them, so the verdict is fail, not reject.

## Checked

- Spike 1: README outcome, stdout.txt (a table for each record plus what each rewrite moved or dropped), run.json (exit 0, ran on HEAD 5f4d8d44). The evidence answers the risk as stated.
- `body_words` in `summary.py`: counts words outside the front matter, as the plan says. The new count also leaves out HTML comments and text after the first Correction heading, which is a new function and fits the plan.
- `branch_changes` in `review_due.py` exists and does a `base...HEAD` diff. It raises ValueError on a shallow clone. `action/knowledge-ci.sh` already unshallows the clone and fetches `origin/$GITHUB_BASE_REF`, though today it does so after `kmctl check`, so the builder has to move that fetch up. This is a build detail.
- `FIRST_BODY` in `scaffold.py` today has a long "Rejected:" list. O5 rewrites it, as planned.
- The pre-commit `kmctl-check` hook runs with `pass_filenames: false`. A staged new record therefore shows as added since HEAD and gets checked at commit, as the plan says.
- Sibling plans:
  - `kmctl-accept-by-suggestion` adds `--base` to `kmctl check` and quotes the record's opening Decision sentence. The optional "Also rejected" line comes after that sentence, so it does not interfere.
  - `kmctl-mcp-server` quotes the Decision sentence too, and falls back to `description` when there is none.
  - `kmctl-decision-bar` leaves the record's shape and length to this ticket.
  - `kmctl-thin-cli` removes `kmctl new`. The plan already names the library function as the place it changes.

## Findings

- p1: O2's check reads the template comment that O1 writes, but O2 does not list O1 under `needs`.
- p2: O1 writes the plain-language rule into the template, which is part of P2, but O1 does not list P2 under `fixes`.
- p3: O3's `touches` leaves out `review_due.py`, where the prose puts the helper that finds added files.

## Notes

- The plan says `--base` is added by this ticket "if it lands first", but `depends_on` lists `kmctl-accept-by-suggestion`, so this ticket cannot land first. The sentence is harmless.
- `kmctl-thin-cli`'s grep test bans removed verb names (such as `kmctl decision supersede`) from docs/ and from check messages. The new reference page and the `decision-length` messages should explain what counts without naming those verbs.
- Without `--base`, an untracked long record that is not part of the commit still fails pre-commit. The plan chose this on purpose.
