# write-docs: skill-creator results

Made with the skill-creator skill (ADR 0007). The four prompts in
`evals.json` are one request of each Diataxis type, run against a copy of this
repository set up with `kmctl init`, with the skill and without it.

## Iteration 1

Scripted checks (the `expectations` in `evals.json`, run by `grade.py` here:
page in the right type folder, listed in docs/README.md, `kmctl check` passes,
no page outside a type folder): 4/4 with the skill and
4/4 without, so those checks do not tell the two apart here. This repository's
`kmctl --help` and rules already lead an agent to `kmctl new doc`.

Read by hand, the pages written with the skill kept closer to their type: the
how-to was 370 words against 590, the explanation carried a Limits section and
links to its decisions, and the baseline tutorial pasted whole files, with
their headings, into the page. Both tutorial runs guessed a wrong install URL.

## Iteration 2

Change: step 4 now says to run the page's commands in a scratch copy and never
to guess a fact the repository does not hold (install URL, package name,
version), writing a TODO instead. Rerun of the tutorial prompt: the agent took
the install command from plugin/hooks/hooks.json and left a TODO where the
repository has no source.

## 2026-12-01: MCP tools instead of removed CLI verbs (kmctl-thin-cli)

The skill creates a page with the `new` tool of kmctl's MCP server (`kind: doc`, `doc_type`) and names the `review_due` tool; the eval definitions say the page is created that way. `grade.py` is unchanged: it grades a run's files, not the tool it used.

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

Fixture: four copies of this repository at the kmctl-thin-cli tree, one per
case. `grade.py` graded the scripted expectations; the two judged ones were
graded by reading the pages.

| Case | Scripted (grade.py) | Judged | Cost, seconds |
|---|---|---|---|
| tutorial | 4/4 | 2/2: edited the existing `get-started-with-kmctl.md` instead of adding a second tutorial, ran each step in a scratch repository, fixed step 7's output; the install command came from the v0.18.0 tag and the README | $0.37, 58 s |
| how-to | 4/4 | 1/1: a new `supersede-a-decision-record.md` from the `new` tool (`kind: doc`, `doc_type: how-to`); it ran `new` and `supersede` in a scratch repository to show their output | $0.58, 88 s |
| reference | 4/4 | 1/1: edited the existing `commands.md` against the `--help` of the seven kept verbs | $0.48, 55 s |
| explanation | 4/4 | 1/1: rewrote the existing `why-one-hook-and-report-only-audits.md`, removing its stale Stop-hook line | $0.64, 109 s |

21 of 21 expectations, $2.07 in all. Nothing failed, but the cases no longer
test what they did: this repository now has a page for three of the four
requests, so the skill's "the page already exists, edit it" path ran and only
the how-to case created a page with the `new` tool. To exercise creation for
every type, run the cases in a copy without those pages.
