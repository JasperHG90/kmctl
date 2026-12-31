---
type: verdict
title: 'Verdict: kmctl-accept-by-suggestion reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-accept-by-suggestion: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T20:19:53+00:00'
slug: kmctl-accept-by-suggestion
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan says, and the operator's hard requirement holds.
`kmctl check --no-drafts --base REF` fails only on drafts whose file the branch
adds. A draft already on main, including one whose link `kmctl mv` rewrites,
never fails another pull request. A base git cannot compare with makes the
check refuse with exit 2 and the fix, so it never falls back to every draft.
The suggest mode, the accept refactor, the docs and ADR 0072 are sound. One
non-blocking design finding: the suggestion comment lets a reviewer accept
in the author's name. Label: fix.

## Checked

- Gate: re-ran `loopctl gate stamp` from the worktree. lint, format, tests
  and integration all pass, and eval rows r1, r2, r3, r4 and r6 pass:
  "stamp green: 1220028fa98d18e582973ab3fa8563516515b013aa0c257a61fe727a26a71bcc".
- r1: re-ran `-k 'added_drafts or draft_base'`, 7 passed. The tests assert an
  added draft fails and a base draft does not, a body edit to a base draft
  passes, no `--base` fails both drafts, an orphan base refuses with exit 2,
  empty stdout and `git fetch` in the message, and the script passes `--base`
  on a ready pull request (it exits nonzero naming 0003 and not 0002) or
  refuses with `origin/nope` and no draft error.
- r2: re-ran `-k base_draft_never_blocks`, 4 passed. They cover both the CLI
  and the action script, an unrelated change, and a `kmctl mv` link rewrite
  inside the base draft. I also tested it myself in a scratch repo. Main held
  draft 0002 linking a practice. A branch ran `kmctl mv` on that practice,
  which rewrote the draft's link. `kmctl check --no-drafts --base origin/main`
  exited 0. I repeated it on a GitHub-style merge commit (main moved ahead,
  detached at origin/main, merged the branch), and again it exited 0. With a
  ready pull_request event, `action/knowledge-ci.sh` printed "Draft decisions
  fail" and exited 0. After a new draft was added on the branch it failed on
  0003 alone.
- Unreadable base: in a shallow clone with no merge base, `kmctl check
  --no-drafts --base origin/main` exited 2 with "refused: git finds no commit
  where HEAD split from 'origin/main' ... fetch the base and full history".
  With a missing base ref and a fetch that fails, the action script still
  passes `--base`, and kmctl refuses with exit 2 ("git finds no branch or
  commit 'origin/nosuch'"). It does not check every draft.
- r3: 3 passed. The test parametrizes LF and CRLF, checks that
  `accepted_text` wrote nothing, and compares bytes with what `accept`
  writes.
- r4: 11 passed. With a fake gh, applying the posted suggestion gives
  `accepted_text`'s bytes, both for an added draft and for a base draft whose
  status line is in the diff. A body-only edit to a base draft posts nothing.
  The Decision sentence is quoted, or the description for an old record. A
  second run posts nothing. A comment with `line: None` is posted again, and
  a person's copy of the mark is ignored. A fork or a bot gets a notice and
  no post. A renamed base draft gets a file comment naming
  `kmctl decision accept 2`. A head with no shared history exits 2 and posts
  nothing.
- r5: live pull request row, pending for the operator's agent. Not judged
  here.
- r6: the command passes. The explainer names Commit suggestion, the how-to
  covers branch protection, and `kmctl check` passes. ADR 0072 names ADR
  0050, the spike (tracked in git, so the link resolves) and the added-only
  rule.
- Code read in full: the `checks.py` draft check and its `_fork` and
  `_decision_names` helpers, `accept.py`, the `agent.py` suggest code, the
  `action.yml` suggest step, `knowledge-ci.sh`, the ci.yml suggest job, and
  every doc and ADR in the diff.
- Builder's points: (1) superseding only 0050's draft-check part, with dated
  Corrections on 0050 and 0068, is right, because 0050 was already
  superseded. (2) Using 0072 is right: the plan said to pick the next free
  number. (3) Confirmed: with `--find-renames`, an added draft whose lines
  are outside the diff only happens when a base draft is renamed, and that
  rename also fails the draft check (the file name is not on the base). Only
  a pull request that renames that draft itself hits this, so the hard
  requirement holds. (4) Security: `uses: ./` runs the pull request's own
  action with `pull-requests: write` only on same-repo pull requests. Their
  authors can already push and edit ci.yml, so this gives them nothing new;
  the knowledge job already runs this way. On a `pull_request` event a fork
  gets a read-only token and no secrets. The ci.yml comment says this, and
  the consumer docs' "runs no code from the pull request" is true for the
  published action, whose kmctl comes from the action's checkout. The agent
  only reads pull request files with `git show`, `ls-tree` and `diff`, and
  parses them as text. No finding. (5) The okf-bundle rule edit (source,
  installed copy and hash) is needed, since the rule would otherwise say
  `--no-drafts` lists every draft. DOC_LINES going from 7 to 8 matches the
  new pinned `uses:` line in the install how-to. (6) CRLF: see Notes.
  (7) Accept errors now start with the record id, and `--by` is checked
  after the record lookup. The only visible change is which error a missing
  record with a bad `--by` reports first. The docs (commands.md:500) list
  the causes, not the wording. Fine.

## Findings

- f1 (design, non-blocking): `suggestion_body` says "If you stand behind it,
  click Commit suggestion to accept it as `human:<author>`". GitHub lets any
  reviewer with write access commit a suggestion. The commit would then be
  the reviewer's, but the `verified` entry would name the author, who never
  said yes. That breaks ADR 0068's point that the entry names the person who
  accepted. A plain text fix is enough: address the author by login (for
  example "@ada, if you stand behind it...") and say a reviewer should not
  commit it for them, and add the same line to ADR 0072's Consequences and
  the accept how-to.

## Notes

- CRLF (builder point 6): the suggestion block drops `\r`, and the tests
  apply suggestions to LF text only, so "same bytes as decision accept" is
  unconfirmed for a CRLF blob on GitHub. CRLF blobs are rare, and the r3
  function-level guarantee holds. Worth one line in ADR 0072 if the live
  check never covers it.
- A file comment never goes outdated, so if a later push brings that draft's
  status line into the diff, no suggestion follows. This is an edge case and
  the CLI path is still named.
- `--relative` paths in suggest assume `inputs.path` is the repository root,
  as the input's description says. A monorepo subfolder would give review
  comment paths GitHub rejects.
