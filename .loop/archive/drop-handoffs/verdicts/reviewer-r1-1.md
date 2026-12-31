---
type: verdict
title: 'Verdict: drop-handoffs reviewer round 1'
description: 'reviewer verdict for round 1 of drop-handoffs: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-02T16:38:38+00:00'
slug: drop-handoffs
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The removal is complete and correct. The handoff kind, `key`, SESSION_ID, the `handoffs` tool, handoffs.py, the briefing lines, review_due's handoff branch, `handoff_key` in ALLOWED_FIELDS, the hook description, the init block row and the CI agent's skip are all gone. No dead imports are left. A leftover `.okf/handoffs/` folder now goes through the normal page path. The docs, the shipped rules and this repo's knowledge match the code. Three non-blocking findings remain: two tests of live code went out with the deleted test file, ADR 0080 drops a rule from ADR 0009 that still applies, and the guide leaves out one removed result key.

## Checked

- Gates: I re-ran `loopctl gate stamp` in the worktree. lint, format, tests, integration and eval rows r1 to r6 all pass, `stamp green: 9251a8fb216dceafbefdfae598f88494ae60353d44779253eeaccf381ebf5815`. `kmctl check` reports "all checks passed".
- Source diff: I read every hunk in action/agent.py, __init__.py, briefing.py, concepts.py, kinds.py, mcp_server.py, okf.py, plugin.py, review_due.py and scaffold.py. review_due still imports and uses has_passed, field and BadFrontMatter in _page. briefing's _clip is still used for skill summaries. `kind` is a Literal, so a call with kind handoff fails pydantic validation, and the error lists the allowed values.
- r1: the test lists the tools over stdio and asserts there is no `handoffs` tool, no `handoff` in the kind enum, no `key` property, and no "handoff" anywhere in the schema, the description or the server instructions. It also asserts that new with kind handoff is an error naming all five kinds and that the tree is unchanged. This matches fails_when.
- r2: text, --json and antigravity output are each checked case-insensitively for "handoff" against a repo holding a live handoff with handoff_key. Matches.
- r3: `kmctl check --json` exits 0 on a bundle with v2.0 handoff pages (type handoff, handoff_key) and a handoffs index. review_due over MCP lists the expired page in `due`, does not list the live one, and returns no expired_handoffs. Matches.
- r4: the test checks all four instruction files, both hooks.json files, the write-docs skill, and init's stdout and every file init writes in a scratch repo. Matches.
- r5: the test asserts the guide exists and names `handoffs`, `handoff` and `.okf/handoffs/`, practice and proposal, and "delete `.okf/handoffs/`". Matches.
- r6: I ran the same git grep myself. It lists 12 tracked files, all on the allow-list. The allow-list is honest. Each entry gives a reason. pin.py, okf's bundle-weaver and backfill, and the recorded agent report are other meanings or vendored text. `.okf/proposals/kmctl-structure-only.md` is a historical proposal that names the old `handoffs` verb. `docs/how-to/README.md` is the generated index carrying the guide's description. I found no untracked file outside the allow-list beyond the new tests, the guide and ADR 0080. The test is one-directional (it never fails when an allowed file stops naming handoffs), which suits its purpose.
- r7 (judgment): ADR 0080 is a draft that supersedes 0008 and 0009 in its Supersedes section. Both old records got only the supersede tool's edits: status deprecated (the same convention as ADR 0006 to 0067) and a dated Corrections line. Their bodies were not rewritten. ADR 0060 has a 2026-12-02 Correction for the dropped scope skip. The manifesto section list, parts and I4 no longer describe handoffs. summary.md drops the handoffs sentence and the 0008 and 0009 citations. overview.md drops the handoffs node, its edges, the table rows, the module list and the "no skill wraps handoffs" line. Pass, with f2 as a consistency gap.
- Interface changes: the briefing --json `state` key and the new tool's `updated` key are both in scope. `state` held only handoff counts, and `updated` was true only for a key update. The guide names `state` but not `updated` (f3). docs/reference/commands.md now lists the --json keys correctly, including okf_missing, which it was missing before. mcp-tools.md lists the result keys without `updated`, and test_docs ties that to the tool's docstring.
- releases.md: the guide is named upgrade-from-v2-0-to-v2-1.md. In scripts/release_notes.py, guide() compares the newest final tag before the new one (v2.0.0) with v2.1.0. Their (major, minor) pairs differ, so it builds `upgrade-from-v2-0-to-v2-1.md` and links it once the guide is on main. A minor bump is handled.
- cli-interface: the only CLI change is the briefing docstring and the --json help string. No verb that writes files changed, so the Next lines are unaffected. The help tests are in the green `tests` gate.
- diagrams-stay-current: the overview's Depicts section no longer names handoffs or handoffs.py, and every module and verb it names still exists. Invariant ids are unchanged.
- I4: the new wording ("There is one: `checked` on the summary") is accurate. test_summary asserts that exact phrase.
- CLAUDE.md is still a symlink to AGENTS.md (`CLAUDE.md -> AGENTS.md`).
- The deployed APM copies under .claude/hooks/claude/.apm/instructions/ match the package sources. The apm.lock.yaml changes are hashes only.

## Findings

- f1 (test-strength, non-blocking): packages/kmctl/tests/test_handoffs.py held `test_has_passed_at_the_exact_instant` and `test_overflowing_timestamp_does_not_crash`. No other test touches has_passed, an exact-instant stale_after, or an edge timestamp. Fix: move both into test_review_due.py or test_okf_fields.py, using a regular page instead of a handoff, for example a page with `stale_after: 0001-01-01T00:00:00+01:00` that review_due must not crash on.
- f2 (docs, non-blocking): ADR 0009's Decision has two parts: handoff_key, and "I4 now reads: kmctl uses the spec's fields plus the extension fields an ADR names". Its correction adds "each extension field needs its own ADR". The second part still applies (checked from ADR 0027), but once 0009 is superseded nothing current states it. Fix: add a Consequences line to draft ADR 0080 saying 0009's I4 rule stands, and point the okf-bundle.md:65 citation (and diagrams-stay-current.md:16 if you touch it) at ADR 0080, or at both. If you edit the shipped copies, update their pinned sha256 in test_apm_package.py.
- f3 (docs, non-blocking): add the removal of `updated` from the new tool's concept result to the guide's list, next to the `state` line.

## Notes

ADR 0080's generated.by reads process:kmctl/1.0.0. That is what the session's pinned kmctl MCP server wrote, and it matches other records, so I did not raise it.
