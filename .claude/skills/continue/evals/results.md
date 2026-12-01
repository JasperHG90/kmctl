# continue: skill-creator results

Made with the skill-creator skill (ADR 0007). The three prompts in `evals.json`
ran against scratch repositories. Iteration 1 used one with four live handoffs
(empty sections) and one expired, and one with none. Iteration 2 used four live
handoffs with their sections filled in. The runs had no AskUserQuestion, so the
skill's text fallback is what ran.

## Iteration 1

| Run | Listed through kmctl handoffs --json | Expired one left out | Acted before the user chose | Tool calls, seconds |
|---|---|---|---|---|
| four handoffs, with skill | yes | yes | no; listed and stopped | 4, 22 s |
| four handoffs, baseline | yes, after reading every handoff file and git | yes | read all four files before any choice | 6, 35 s |
| none, with skill | yes | n/a | no; said none and suggested /handoff | 4, 19 s |
| none, baseline | yes, after ls, git, find, briefing and review due | n/a | no; offered three options | 6, 36 s |

In iteration 1 the pick run listed all four handoffs as text, which fails
expectation 2 (three plus `more`): the fallback for no AskUserQuestion did not
keep the limit, and no run reached step 3.

## Iteration 2

Change: the text fallback offers the same three plus `more`, and a message that
already names the handoffs skips the question. The handoffs in the fixture had
real content this time.

| Run | Expectations | Tool calls, seconds |
|---|---|---|
| `/continue` (four handoffs) | 3/3: listed through kmctl, three newest plus `more`, read nothing and stopped | 4, 20 s |
| `/continue the parser refactor and the CI action ones` | 3/3: read only those two, one brief with where each stands, how they connect and next steps, ended with the question | not recorded |

The pick through AskUserQuestion itself was not exercised: the eval runner has
no AskUserQuestion, so the text fallback is what ran.

## 2026-12-01: MCP tools instead of removed CLI verbs (kmctl-thin-cli)

The skill lists live handoffs with the `handoffs` tool of kmctl's MCP server instead of `kmctl handoffs --json`; the eval definition names the tool.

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

Fixtures: a repository with four live handoffs whose sections are filled in
and one expired (30 days old), and one with none.

| Case | Expectations | Cost, seconds |
|---|---|---|
| `/continue` (four live handoffs) | 3/3: listed through the `handoffs` tool and nothing else, the three newest plus `more` as text (no AskUserQuestion in `claude -p`), the expired one left out, read nothing and stopped | $0.10, 8 s |
| `what was I working on? /continue` (none) | 3/3: said there are no live handoffs, suggested `/handoff`, wrote nothing | $0.10, 10 s |
| `/continue the parser refactor and the CI action ones` | 3/3: read only those two, one brief with where each stands, how they connect (the release workflow needs the parser's tests) and next steps, ended with the question | $0.12, 16 s |

9 of 9 expectations, $0.32 in all. Nothing failed.
