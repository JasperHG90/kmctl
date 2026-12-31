---
type: verdict
title: 'Verdict: kmctl-thin-cli reviewer round 1'
description: 'reviewer verdict for round 1 of kmctl-thin-cli: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-30T23:49:21+00:00'
slug: kmctl-thin-cli
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The CLI cut, the candidates tool, the tidy step, the OpenCode removal and the moves to the MCP tools are sound, and I re-ran the gates green. The change fails on r7 alone: no changed skill's evals were rerun, and the agy audit run was not done. Calling that "deferred to release" does not meet the signed row, and the stated reason (only a release provides `kmctl mcp`) is not true. If the operator accepts the deferral, they amend r7 and this passes once f2 to f4 are dealt with. The other three findings are plain fixes.

## Checked

- Gates: `loopctl gate stamp` from the worktree passed lint, format, tests and integration, and eval rows r1 to r6. It printed "stamp green: 68627a7600ddfb21fae12bd1d4b0588646c19874ab435f0da6f5ec23f3d983cf".
- r1: `test_help_lists_exactly_the_kept_verbs` compares the parsed `--help` table and the Typer command tree with KEPT. `test_removed_verb_exits_2_with_no_such_command` covers all nine removed verbs. `test_cli_accept_writes_the_bytes_the_library_writes` compares the file with `accepted_text` at the time it reports. Each asserts its fails_when.
- r2: two tests call the tool through the in-process `mcp.Client`, with and without `since`, and compare it with the library's JSON. A third covers the refusal as a tool error.
- r3: `test_no_removed_verb_on_a_shipped_surface` greps every row surface for `kmctl (new|mv|decision|review|handoffs|schema|summary|verify|plugin)` and leaves out only dated results.md files and kmaudit pages. I also ran a wider grep across the repo, including backtick forms, `plugin patch`, `decision accept`, `review due`, tests, scripts, `.github`, AGENTS.md and the manifesto. The only hits left are records (release notes, ADRs, the proposal, the log, fixtures) and negative assertions in tests. The action's suggestion and file-comment texts and its notice now say `kmctl accept N`. The clash message test asserts the mv tool call and no `kmctl mv`. The briefing budget test passes.
- r4: I read `tidy`, `drop_apm_okf_stop` and the tests in test_init.py and test_antigravity.py. The Stop handler only goes when its command matches APM's exact string, so other Stop hooks and other named groups stay. The test diffs the whole tree before and after. The tidy step removes `.agents/plugins/kmctl/` but keeps `.agents/plugins/other/`. Of the agents, only those with `mode: subagent` in their front matter go, so APM's own bundle-weaver stays. The user's `.opencode/rules/mine.md`, `plugins/mine.js` and other opencode.json keys stay too. A second run removes nothing. The update help names the drop condition. The starter recipes test checks that apm install comes before kmctl update. The `-k` filter selects 29 relevant tests (I collected them).
- r5 (amended): I ran the grep. It is clean apart from `plugin.py`'s tidy constants and `__init__.py`'s update epilog. Both must name OpenCode, because r4 makes update remove the OpenCode files. No other src file is excluded, so the exclusion is justified and as narrow as it can be at file level.
- r6: the Antigravity copies are in sync (`sync_antigravity_rules.py --check` exits 0). The two `.claude/rules/` files differ from the package copies only where they already differed (repo-specific lines, `paths:` against `applyTo:`), and the ADR 0075 edits are the same in both. I read the rules diff. The OLD_RULES hashes for docs-layout and okf-bundle were repinned, and their comment adds ADR 0075 with the right subject. The rule bodies change only verb wording (new/mv/supersede/review_due tools, `kmctl accept`, the `decisions` tool with status draft), so the repin is honest. The `review_due` tool does take `base`, and `new` takes `kind`, `doc_type`, `draft`, `sources` and `key`, as the rules and skills now say.
- r7 (judgment): ADR 0075 exists. The manifesto and overview name the kept verbs and the ten tools. Every Verbs entry in the overview's Depicts list resolves to a kept CLI verb or an MCP tool. The eval half fails (f1).
- Tests not weakened: I counted test functions per file against main and diffed the names. The ones removed test output from removed verbs (Next lines, "no live handoffs", the candidates table) or the old-plugin and pre-0014 migrations the plan removes. Rewritten tests call the library or the MCP client with the same assertions. Refusals moved from exit code and stderr to `pytest.raises` with the same message match.
- Builder's points: (2) user scope: the old patch already did Antigravity and OpenCode at project scope only, and the removed Claude user-scope steps are the migrations the plan drops, so stopping user-scope docs at `apm install -g` is right. (3) The briefing line is fine and within budget. (4) Tutorial step 4 now needs an agent, which the "Before you start" section says, with a link to install. Acceptable, though the lesson is less certain to succeed than a shell step. (5) See f2. (6) Supersedes: 0024 is wholly superseded. 0018's second half (taking APM's broken handler out) lives on, but ADR 0075 states it, so deprecating 0018 loses nothing. 0021's surviving point (APM replaces plugin install and remove) is held by 0014. Each partial supersede names the part it replaces honestly.

## Findings

- f1 (blocking, missing): r7's eval reruns and the agy audit run are missing. The deferral needs the operator, through an amended r7.
- f2 (non-blocking, design): refusals that reach MCP callers name CLI flags that no longer exist.
- f3 (non-blocking, design): an unasked kmctl block was added to this repository's AGENTS.md.
- f4 (non-blocking, nit): the doubled "the" in ADR 0075 and ADR 0008, and the stale OpenCode comment in devcontainer.json.

## Notes

`tidy` deletes `.opencode/rules/{okf-bundle,docs-layout,diagrams-stay-current,manifesto-invariants}.md` whatever they hold, as the old `opencode.undo` did. A user's own file with one of those names would go too. That is unlikely, and it matches the old behaviour, so this is not a finding.
