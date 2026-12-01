# audit: skill-creator results

Made with the skill-creator skill (ADR 0007), together with the
`kmctl-auditor` agent and the three review skills it follows. The two prompts
in `evals.json` ran on two real bundles:

- `/audit the decision log` on a copy of this repository (9 records), with the
  skill and without it.
- `/audit the architecture docs` on loop-harness at `/home/vscode/workspace`
  (10 pages), read only, with the skill and without it.
- `/audit the practices` on loop-harness (8 pages), with the skill only, in
  iteration 2.

In the runs with the skill the agent was not installed, so the run did the
agent's job itself from `plugin/agents/kmctl-auditor.md`, reading only.
`sample-findings.json` is the findings block from the iteration-1
loop-harness run.

## Iteration 1

kmctl decisions: 8 holds, 1 unsure. The baseline found what the skill
missed: every record carries `decision_status` and `decided_on`, which no ADR
allows (I4, ADR 0009); seven records have no Consequences section; and ADR
0002 says the briefing names skills, which it does not.

loop-harness architecture: 6 of 10 drifted. An independent check of each
drifted claim against the code found all 6 pages really drifted (12 claims
real, 0 false). That check found nothing more on the two holds pages it
re-checked (lifecycle and release), but iteration 2 found real drift on both,
so the holds verdicts were wrong. The baseline (128k tokens, 498 s, no
findings block) called 8 of the 10 pages drifted, plus `index.md`, which is not
a concept. What
it caught that the skill did not was mostly lists the page presents as
complete that miss items.

Changes: the decision review checks every claim in a record, its required
sections and any field no ADR allows, and links both ways; the architecture
review checks that a list presented as complete is complete; the agent may not
call a page holds when it checked only part of it.

## Iteration 2

kmctl decisions: 9 drifted, 0 holds. It found all three things the baseline
found, with a substantive drift in ADR 0002 and missing sections or unapproved
fields in the rest. The ticket `adr-audit-fixes` fixes them.

loop-harness architecture: 10 of 10 drifted, four of them by one small item.
An independent check (`verification.md` in the run's folder) split the
findings into 34 claims: **31 real, 0 false, 3 weak** (true but trivial, or a
list the page does not present as complete). All 10 pages have at least one
real claim. It now catches the incomplete lists the baseline found, and the
findings block parses in the shape `sample-findings.json` shows.

loop-harness practices: 1 drifted, 6 unsure, 1 holds. The drifted page
states a lesson with no exceptions, and a later ADR (0035) made one; the page
does not mention it. The six unsure pages rest on counts from v1 files that
are not in the checkout, so the agent said what it would need instead of
guessing, which is what the practices review asks. The holds page's figures
all match a prototype that can rerun them.

## Limits

- Both bundles are small (9 records, 10 pages): one batch each, so batching
  across several agents was not exercised.
- One run per configuration, so no variance figures.

## 2026-12-01: MCP tools instead of removed CLI verbs (kmctl-thin-cli)

The skill gets the due list from the `review_due` tool of kmctl's MCP server instead of `kmctl review due --json`. Where no `kmctl-auditor` agent exists (Antigravity, which gets no agents since the patch verb went), it does the review step itself with the review skill's text and read-only tools; Claude Code still dispatches the agent. The eval definitions name the tool.

### Rerun in Claude Code, 2026-12-01

Run with the skill-creator method in Claude Code 2.1.333 (`claude -p`,
Claude Opus 5.5), one session per case. Each scratch project served
`kmctl mcp` from the kmctl-thin-cli checkout through a project `.mcp.json`
(`uv run --project <checkout> kmctl mcp`), had the skill copied into
`.claude/skills/` and kmctl's rules into `.claude/rules/`, and ran with
`--strict-mcp-config`, `--setting-sources project`, only the tools the case
needs allowed, and stdin from /dev/null. One run per case, with the skill
only: the old skill calls CLI verbs this change removed, so an `old_skill`
baseline would only show those verbs failing.

Fixtures: kmctl's repository at the commit before `adr-audit-fixes` merged
(9 decision records), and loop-harness at `8318eb7a` (10 architecture pages,
8 practices), the bundles iterations 1 and 2 used. The `kmctl-auditor` agent
and the three review skills were installed beside the skill. `review_due`
lists none of those pages today (they have no `stale_after` or `sources`),
so each fixture set `stale_after: 2026-11-01` on the pages in scope, left
uncommitted, to make them due. Allowed: Skill, Read, Glob, Grep, Agent,
`review_due`, and read-only git. The loop-harness clones carry a project
setting that loads the loop-harness plugin, so those sessions had its hooks
too.

| Case | Expectations | Verdicts | Cost, seconds |
|---|---|---|---|
| `/audit the decision log` (kmctl) | 6/6: due list from `review_due`, only decisions kept; tree unchanged; findings block in the sample's shape; ADR 0002's claim that the briefing names skills, the `decision_status` and `decided_on` fields, and the seven records with no Consequences all reported | 9 drifted | $1.33, 252 s |
| `/audit the architecture docs` (loop-harness) | 5/5: due list from `review_due`, the proposal and handoffs left out and counted; tree unchanged; each drifted entry cites page and code lines; lists presented as complete checked (loop-state, command-surface) | 8 drifted, 2 holds | $3.12, 334 s |
| `/audit the practices` (loop-harness) | 4/4: due list from `review_due`; tree unchanged; seven pages whose v1 sources are missing marked unsure with what would settle them; the holds verdict cites `judge.py:27` and its prototype | 7 unsure, 1 holds | $0.97, 192 s |

15 of 15 expectations, $5.42 in all. In each run the skill dispatched the
`kmctl-auditor` agent (two batches for architecture). The independent check
of the architecture claims was a spot check of five (the stage set in
`stores/models.py:37`, the three missing `checks/` modules, the state-guard
matcher, the six event streams), all real, not a full pass as in iteration 2.
Iteration 2 found drift on `release` and `unknowns-triage`; this run called
both holds.

By-hand agy run: not done here, and not this ticket's to do. It is an
operator check listed on `.okf/proposals/kmctl-structure-only-acceptance.md`
("The audit skill in Antigravity, by hand"), because agy cannot run headless
without widened permissions. Record its result below when it runs.
