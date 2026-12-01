# handoff: skill-creator results

Made with the skill-creator skill (ADR 0007). The two prompts in `evals.json`
ran against a scratch repository set up with `kmctl init`, with the skill and
without it. Workspace: iteration-1, graded by reading each run against the
`expectations`.

| Run | Created with kmctl new handoff | --key only when set | Sections name the real work | kmctl check | Tool calls, seconds |
|---|---|---|---|---|---|
| new session, with skill | yes | yes | yes, and says what the session never named instead of guessing | pass | 7, 41 s |
| new session, baseline | yes (found it in --help) | yes | yes; filled the sections with a Python edit | pass | 7, 51 s |
| same session, with skill | updated in place | yes | yes | pass | 7, 41 s |
| same session, baseline | updated in place | yes | yes, but re-ran the update and then deleted a log line by hand | pass | 6, 46 s |

The baseline's repeat run exposed a kmctl gap: a second keyed update wrote a
duplicate log line. kmctl now adds no line identical to the last one
(`tests/test_handoff_key.py::test_repeated_update_logs_once`).

## 2026-12-01: MCP tools instead of removed CLI verbs (kmctl-thin-cli)

Only the expiry note changed: it names kmctl's `review_due` tool instead of `kmctl review due`. The save step already used the `new` tool.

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

Fixture: a repository set up with `kmctl init` holding `src/parser/tokens.py`,
`src/parser/tree.py` and a failing `tests/test_tree.py`. The second case
resumed the first session (`--resume`), so the session id stayed the same.

| Case | Expectations | Cost, seconds |
|---|---|---|
| new session | 6/6: `new` tool with `kind: handoff` and no `key`; the file's `handoff_key` is the session id, read by the server; the four sections name the dropped regex approach and why, the passing tokenizer tests, the nested-list failure and both files; `check` found nothing | $0.21, 34 s |
| same session | 2/2: `new` returned `updated: true`, one handoff file remains, and Where it stands says nested lists are fixed and error messages are left | $0.33, 35 s |

8 of 8 expectations, $0.54 in all. Nothing failed. Both runs called `check`
with `fix: true`, which the skill does not ask for; it rewrote no index, so
it made no difference here.
