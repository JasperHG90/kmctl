---
type: plan
title: 'Plan: kmctl-mcp-server'
description: kmctl mcp serves new, accept (behind MCP elicitation), supersede, mv, check, review due, decisions, handoffs and schema as tools of a stdio MCP server that kmctl's APM package installs at its own release tag for Claude Code and Antigravity.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T11:49:49+00:00'
slug: kmctl-mcp-server
epic: kmctl-structure-only
depends_on:
- kmctl-cut-ceremony
- kmctl-briefing-ci-explainer
- kmctl-accept-by-suggestion
- kmctl-short-decisions
priority: null
schema_version: '2.0'
---

# kmctl-mcp-server

Relayed from: none

## Intent

Items 5 and 7 of .okf/proposals/kmctl-structure-only.md (untracked in git when this plan was written), decided by the
maintainer: agents drive kmctl through a stdio MCP server, and an agent
asks the person to accept a decision through MCP elicitation, so the agent
cannot accept on its own. This ticket adds the server and its tools and
removes no CLI verb: cutting the CLI down is `kmctl-thin-cli`, which
depends on this ticket.

**The server.** `kmctl mcp` starts a stdio MCP server built like kmaudit's
(`packages/kmaudit/src/kmaudit/mcp_server.py`, ADR 0043):
`mcp.server.mcpserver.MCPServer` from `mcp>=2.3.0`, added to
`packages/kmctl/pyproject.toml` with `uv add`. Its tools, each a thin
wrapper over the library function the CLI verb calls, so both write the
same bytes:

| Tool | Library function | CLI verb it mirrors |
|---|---|---|
| `new` (kind: decision, practice, proposal, prototype, handoff, doc) | `kmctl.concepts.new_concept`; `kmctl.docs.new_doc` for doc | `kmctl new KIND`, `kmctl new doc TYPE` |
| `accept` | the accept function `kmctl-cut-ceremony` leaves in `kmctl.accept` | `kmctl decision accept` / `kmctl accept` |
| `supersede` | `kmctl.supersede.supersede` | `kmctl decision supersede` |
| `mv` | `kmctl.mv.mv` | `kmctl mv` |
| `check` | `kmctl.checks.run_checks` (and the `--fix` writes) | `kmctl check` |
| `review_due` | `kmctl.review_due.review_due` | `kmctl review due` |
| `decisions` | a new `kmctl.decisions.list_decisions` | none |
| `handoffs` | `kmctl.handoffs.live_handoffs` | `kmctl handoffs` |
| `schema` | `kmctl.kinds.schema` | `kmctl schema` |

`new` covers every kind `kmctl new` has today, because `kmctl-thin-cli`
removes the whole `new` verb from the CLI. Its inputs follow the CLI's:
title and description for every kind; `sources` and `stale_after` for the
concept kinds; `draft` for a decision; `doc_type` (tutorial, how-to,
reference, explanation) for a doc; and `key` for a handoff. Today the
handoff skill passes `$CLAUDE_CODE_SESSION_ID` through the shell
(`packages/kmctl/apm/.apm/skills/handoff/SKILL.md`). With the tool, the
server fills `key` in itself: Claude Code 2.1.332 starts a stdio MCP server
with `CLAUDE_CODE_SESSION_ID` set to the session's id in its environment
(a probe server run under `claude -p` on 2026-11-30; no committed script),
so for a handoff with no `key` the tool reads that variable. The argument's
description says: leave it out in Claude Code, where the server reads the
session id itself; pass a key only to tie the handoff to another session;
in Antigravity, which sets no such variable, leave it out, so each handoff
is a new file, as it is there today. An empty key is refused,
as the CLI refuses it. The handoff skill moves to the tool in this ticket.
`decision candidates` is not a tool here: it becomes one in
`kmctl-thin-cli`.

`decisions` is the one tool with no CLI verb: it lists the decision
records with number, title, status and description, takes a status filter
(`draft` means open), and for each draft names the accept routes: the
`accept` tool, the CLI accept verb with its number, and the suggestion on
the pull request.

Search and reading stay with okf's MCP server (`search_concepts`,
`read_concept`, `get_neighbors`, which kmctl's package already installs as
`bundle`); kmctl's server duplicates none of them. The okf-bundle rule
(Claude Code and Antigravity copies) and the briefing route agents to okf's
tools to search and read knowledge, to `decisions` for open decisions, and
to kmctl's tools to write. The briefing is at 456 of its 500-token budget
(invariant I3), so its `Verbs:` routing line in
`packages/kmctl/src/kmctl/briefing.py` is reworded rather than a line
added.

Each tool takes `path`, the repository, and returns JSON. A relative path
resolves from the directory the harness starts the server in, walking up to
the repository root (the first folder with `.git`), as okf's launcher walks
up to `.okf/`; the server's instructions say an absolute path is safest,
because the folder Antigravity starts a server in is still unknown
(spike:antigravity-harness/4). A refusal is
a tool error, `refused: REASON`, naming the fix, as kmaudit's are. The
work runs in a worker thread and every subprocess gets `stdin=DEVNULL`,
because stdin and stdout carry the MCP messages. `mcp` is imported only
inside `kmctl mcp`, so `kmctl --help` and the other verbs load no more
than today (the help tests already check that `--help` loads no command
logic). Adding `mcp` grows kmctl's install from 19 to 39 packages and from
20 MB to 42 MB of site-packages (measured with `uv pip compile` and
`uv pip install` on Python 3.12, 2026-11-30); the CI action and the
pre-commit hook install kmctl too, so they pay it.

**Accept behind elicitation.** The `accept` tool follows the spike
`.okf/prototypes/mcp-elicitation/`: it asks through a `Resolve`/`Elicit`
resolver, never `ctx.elicit()`, which fails on MCP 2026-07-28. The form has
one field, the identity, filled in with the `human:<github-login>` default
the CLI's accept uses, and no checkbox. Its message quotes the record's
Decision sentence, which the sibling ticket `kmctl-short-decisions`
introduces, and falls back to the record's `description` for a record
without one. With no checkbox, so nothing on it can contradict the
Accept button. Only the `accept` action writes; `decline` and `cancel`
(what a headless Claude Code sends) write nothing and say so. A client
that did not declare the `elicitation` capability gets a refusal naming
`kmctl decision accept N` for a person at a terminal, never a silent accept. The
agent passes the decision number and nothing else: the tool takes no
identity argument. The result names what it wrote: the file, the new
status and the `verified` entry. The okf-bundle rule tells agents to
accept through this tool and never to run the CLI accept verb for the person.
Every message this ticket ships names the verb as it exists when it merges,
`kmctl decision accept N`; `kmctl-thin-cli` renames it to `kmctl accept N`
and updates these messages with it (review finding p3, plan round 2).
Measured over this repository's history: all 12 `Accepted decisions/...`
lines in `.okf/log.md` landed in commits co-authored by Claude (`git log
-G` on the log line, then the commit's `Co-Authored-By`), so every
acceptance so far was typed by an agent, and only the session shows the
person agreed.

**Without a dialog.** Antigravity (agy) gets the same server and tools.
The operator ran the elicitation prototype in an interactive agy 1.5.20
session (the Antigravity section of
`.okf/prototypes/mcp-elicitation/README.md`, and its event log
events-agy.jsonl in the same folder, not yet tracked): agy declares the
`elicitation` capability (`form` and `url`), asks twice, and the server
receives `cancel` 1 ms after the second ask, with no dialog shown. The
tool's result reached the agent, which reported `action=cancel data=None`
to the person. So agy calls the tool back with `cancel`, and the message O6
returns on a cancel reaches the agent. As a second route that does not rely
on that answer, the `accept` tool's description and the server's
instructions name the other ways to accept (`kmctl decision accept N`, and the
suggestion on the pull request), so an agent knows them before it calls.
So two cases need a clear answer:

- A client that does not declare the capability gets a refusal from
  `accept` that tells the agent to point the person at the CLI's accept
  verb with the number (`kmctl decision accept N` today; `kmctl-thin-cli`
  renames it to `kmctl accept N`) or at the suggestion the CI action posts on the pull request
  (`kmctl-accept-by-suggestion`).
- A `cancel` answer, which is what agy sends, gets a result that says
  "nothing was written; if you saw no dialog, your client cannot show one:
  run `kmctl decision accept N` or commit the suggestion on the pull request", with
  the number filled in.

Every other tool works the same in both harnesses. The docs carry a
warning for Antigravity users: no dialog there, so accept with the CLI or
the pull request suggestion. OpenCode is not a target of this ticket.

**Install and the pin.** `packages/kmctl/apm/apm.yml` declares the server
under `dependencies.mcp`, as kmaudit's package does: `uvx --from
git+https://github.com/JasperHG90/kmctl@vX.Y.Z#subdirectory=packages/kmctl
kmctl mcp` (kmctl builds from `packages/kmctl` since v0.12.2, so the URL
needs the fragment). The shared package (not `packages/kmctl/apm/claude/`) carries it, so
it reaches every target: APM writes a direct dependency's server to
`.mcp.json` for Claude Code and .agents/mcp_config.json for Antigravity
(ADR 0020), as it already does for okf's `bundle`
server, which agy starts from .agents/mcp_config.json
(spike:apm-hands-back/2). The pin is
kept the way kmaudit keeps its own: `scripts/release.py set` rewrites the
tag in the server's args with the version, and a test fails when the tag
differs from the package's `version:`. Because the server comes from the
package at the ref `apm.lock.yaml` pins, it runs the release the lock pins,
which is what ADR 0026 asks of the `kmctl` on PATH; ADR 0026's hand-off
finds the same release in the lock and runs in place. ADR 0026 rejected
calling kmctl by tag through uvx for hooks and skills (2.3 s per call,
fails offline); a server starts once per session, so it pays that once, and
offline with no cached build it fails to start, which costs the tools but
not the session (the SessionStart hook does not use the server, invariant
I1). Until the next release the tag names the version that release will get,
as kmaudit's did before its first release. `kmctl doctor` gains a check per
harness (`claude.kmctl-mcp` and `antigravity.kmctl-mcp`) that APM wrote the kmctl server as the package
declares it, beside the okf-mcp checks it has. The SessionStart briefing stays the one hook; no
Stop hook is added.

**Docs and records.** A reference page lists every tool, its inputs and
what it returns. The explainer page `kmctl-briefing-ci-explainer` writes on when to
do what gains "the agent asks you in a dialog" for accepting a decision,
and its "ask your agent what is due for review" step names the `review_due`
tool once it exists.
The install how-to says APM installs the server and doctor checks it, and
the reference page and the explainer carry a warning callout for
Antigravity users: no dialog there, accept with the CLI or the pull
request suggestion. A
new decision record covers the MCP surface (the tools, accept behind
elicitation, the pin by tag); it cites ADR 0020, 0026 and 0043 and
supersedes none of them, since APM still installs the server and the kmctl
on PATH still follows the lock. The manifesto's design section and the
architecture overview (with its Depicts list) name `kmctl mcp`.

It worked when an MCP client test over stdio lists exactly the nine tools,
`new` writes a decision byte for byte as `kmctl new decision` does, and
`accept` writes `status: stable` and the `verified` entry only when the
elicitation comes back `accept`, and refuses a client without the
`elicitation` capability with a message naming the CLI accept verb and the
pull request suggestion, and answers a `cancel` with "nothing was written"
and the same two routes.

## Problems

- P1: Agents reach kmctl only through shell commands, so a harness or agent without a shell cannot create, move, check or list knowledge, and every call is help text and stdout to parse.
- P2: Nothing stops an agent from accepting a decision itself: `kmctl decision accept` runs for whoever types it, so only the rule's wording says a person agreed.
- P3: kmctl's APM package declares only okf's MCP server, and `kmctl doctor` checks only that one, so nothing installs or checks a kmctl server.
- P4: Neither the briefing nor the shipped rules say that okf's MCP server searches and reads knowledge, nor list the open decisions; they route agents to CLI verbs only, so an agent greps the bundle or parses `kmctl check --no-drafts` output to find what is open.
- P5: A superseding record says why in three forms: the bare `Supersedes [ADR N](link).` line `kmctl decision supersede` appends, an unlinked hand-written "Supersedes ADR N because ..." in the Decision section (ADRs 0069, 0070), and other wordings (ADR 0066's bullet, ADR 0072's partial line); the operator found it inconsistent on 2026-11-30

## Goals

- G1: Agents drive kmctl's writes and checks through MCP tools that call the same library functions as the CLI.
- G2: An agent can get a decision accepted only by a person answering a dialog in their client.
- G3: `apm install` brings the kmctl server at the package's own release, in Claude Code and Antigravity alike, and `kmctl doctor` says when it is missing or differs.
- G4: Agents use one tool per job: okf's tools to search and read, kmctl's `decisions` to find open decisions, kmctl's tools to write.
- G5: Every superseding record lists each record it supersedes under one `## Supersedes` heading, with a link and a reason, written by code and checked

## Outcomes

### O1: kmctl mcp serves new, supersede, mv, check, review_due, handoffs and schema over stdio
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `kmctl mcp`, `packages/kmctl/apm/.apm/skills/handoff/SKILL.md`, `new:packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/pyproject.toml`, `uv.lock`, `new:packages/kmctl/tests/test_mcp_server.py`, `packages/kmctl/tests/test_help.py`
- checked by: a stdio MCP client test that lists exactly the tools; a test per tool that its result matches the CLI verb's `--json` on the same fixture repository (for `new`, the same file bytes and index line for each of decision, practice, proposal, prototype, handoff and doc; a handoff with the same `key` is updated in place; with no `key` and `CLAUDE_CODE_SESSION_ID` set in the server's environment, a second handoff updates the first; with no `key` and the variable unset, as in Antigravity, each is a new file; an empty key is refused; the `key` argument's description says the server reads the session id in Claude Code and to leave it out in Antigravity); a refusal test that the tool error starts `refused:` and names the fix; the help test that `kmctl --help` does not import `mcp`
- seen by: calling code

### O2: The accept tool writes only when the person answers accept in an elicitation dialog
- kind: behaviour
- goal: G2
- fixes: P2
- needs: O1
- touches: `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/src/kmctl/accept.py`, `packages/kmctl/tests/test_mcp_server.py`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`
- checked by: stdio client tests with an elicitation callback: the dialog's message quotes the record's Decision sentence, and the `description` for a record without one; `accept` writes `status: stable` and the `verified` entry and the result names the file, status and entry; `decline` and `cancel` leave the file's bytes unchanged and say nothing was written; the form's schema has the identity field alone, no boolean; the tool's input schema has no identity argument; a by-hand run in interactive Claude Code shows the dialog, recorded in the build notes
- seen by: operator

### O3: kmctl's APM package installs the server at its release tag and doctor checks it
- kind: behaviour
- goal: G3
- fixes: P3
- needs: O1
- touches: `packages/kmctl/apm/apm.yml`, `scripts/release.py`, `packages/kmctl/src/kmctl/doctor.py`, `packages/kmctl/src/kmctl/plugin.py`, `packages/kmctl/src/kmctl/antigravity.py`, `packages/kmctl/tests/test_apm_package.py`, `packages/kmctl/tests/test_doctor.py`, `tests/scripts/test_release.py`
- checked by: a test that the shared package (not a harness sub-package) declares the server and its args name `@v<version>#subdirectory=packages/kmctl` and `kmctl mcp`; a release test that `release.py set` rewrites that tag; doctor tests for claude and antigravity (pass when APM's file has the server as declared, fail with the `apm install` fix when it is missing or differs); the invariant I1 tests still pass with one SessionStart hook
- seen by: operator

### O5: Without the elicitation capability, accept refuses and names the person's other routes
- kind: behaviour
- goal: G2
- fixes: P2
- needs: O2
- touches: `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/tests/test_mcp_server.py`
- checked by: a stdio client test that declares no `elicitation` capability: `accept` is a tool error starting `refused:` that names the CLI accept verb with the number and the pull request suggestion, the decision file's bytes are unchanged, and the named verb exists in `kmctl --help`; the same client still gets results from every other tool
- seen by: operator

### O6: A cancelled accept says nothing was written and names the routes that need no dialog
- kind: behaviour
- goal: G2
- fixes: P2
- needs: O2
- touches: `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/tests/test_mcp_server.py`
- checked by: a stdio client test whose client declares `elicitation` and answers `cancel` at once, as agy 1.5.20 does (the Antigravity section of `.okf/prototypes/mcp-elicitation/README.md`): the decision file's bytes are unchanged, and the result says nothing was written and, if no dialog showed, to run the CLI accept verb with the number or commit the suggestion on the pull request; `decline` gets a plain "nothing was written"; a test that the `accept` tool's description and the server's instructions name `kmctl decision accept N` (a verb `kmctl --help` lists when this ticket merges) and the pull request suggestion
- seen by: operator

### O7: The decisions tool lists decision records and names the accept routes for each draft
- kind: behaviour
- goal: G4
- fixes: P4
- needs: O1
- touches: `new:packages/kmctl/src/kmctl/decisions.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `packages/kmctl/tests/test_mcp_server.py`, `packages/kmctl/tests/test_mcp_server.py`
- checked by: tests on a fixture bundle that `decisions` returns every record's number, title, status and description; that `status: draft` returns only the drafts; and that each draft names the `accept` tool, the CLI accept verb with its number and the pull request suggestion
- seen by: calling code

### O8: The briefing and the shipped rules route agents to okf's tools to read, decisions to find open ones, and kmctl's tools to write
- kind: behaviour
- goal: G4
- fixes: P4
- needs: O1, O7
- touches: `packages/kmctl/src/kmctl/briefing.py`, `packages/kmctl/tests/test_briefing.py`, `packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md`, `packages/kmctl/apm/antigravity/.apm/instructions/okf-bundle.instructions.md`, `scripts/sync_antigravity_rules.py`
- checked by: a briefing test that the routing names `search_concepts`, `read_concept`, `get_neighbors`, `decisions` and kmctl's write tools, and the I3 test that the briefing stays under 500 tokens (it gains no line); a test that both rule copies name the same tools and the Antigravity copy is in sync
- seen by: operator

### O4: The docs and the decision record describe the MCP surface
- kind: support
- goal: G1
- fixes: P1
- needs: O1, O2, O3, O5, O6, O7, O8
- touches: `new:docs/reference/mcp-tools.md`, `docs/reference/README.md`, `docs/explanation/*.md`, `docs/how-to/install-kmctl-with-apm.md`, `packages/kmctl/README.md`, `new:.okf/decisions/0074-agents-drive-kmctl-through-its-mcp-server-and-accept-a-decision-only-through-a-dialog.md`, `.okf/decisions/index.md`, `.okf/manifesto.md`, `.okf/architecture/overview.md`
- checked by: `kmctl check` passes; the new decision record takes the next free number, picked at build time with `kmctl new decision` (0064 and 0065 are taken, and earlier tickets in the epic add records, so 0067 in touches is a placeholder); a docs test that every tool the server lists appears in the reference page; the explainer page names the dialog for accepting a decision; the reference page and the explainer carry the Antigravity warning (no dialog; use the CLI or the pull request suggestion); the overview's Depicts list names `kmctl mcp` and `mcp_server.py` and every id in it resolves
- seen by: operator

### O9: A superseding record lists what it supersedes under a `## Supersedes` heading, written by code with a required reason
- kind: behaviour
- goal: G5
- fixes: P5
- needs: O1, O2
- touches: `packages/kmctl/src/kmctl/supersede.py`, `packages/kmctl/src/kmctl/kinds.py`, `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/tests/test_supersede.py`, `packages/kmctl/tests/test_check.py`, `.okf/decisions/0066-kmctl-writes-nothing-to-the-log.md`, `.okf/decisions/0069-the-summary-is-best-effort-with-no-ack-and-no-freshness-check.md`, `.okf/decisions/0070-review-due-runs-on-demand-not-in-the-briefing-or-ci.md`
- checked by: tests that the library's supersede adds, as the last section of the new record, a `## Supersedes` heading with one bullet per superseded record, `- [ADR N](file): <reason>.` (with a `part`, `- The <part> of [ADR N](file): <reason>.` for a record already superseded); that superseding writes the old record's line `- YYYY-MM-DD: superseded by [ADR N](file).` under its `## Corrections` section (the shape `kmctl-short-decisions` defines) and the `.okf/` index's "(superseded by ADR N)" marker reads that line as well as old records' `Superseded by` line; that the MCP `supersede` tool's input schema marks the reason required and refuses an empty one with the fix; that the decision schema (`kmctl schema decision`) names the section as optional and last; that `kmctl check` fails when a `## Supersedes` bullet's link does not resolve or names a record that is not deprecated, naming the fix; that the CLI verb is unchanged (`kmctl-thin-cli` removes it); and that ADRs 0066 to 0072 each list every record they supersede in that section, with no other "supersedes" wording left in their bodies (the operator chose a heading over a sentence on 2026-11-30)
- seen by: operator

## Could invalidate this plan

- Antigravity (agy) may not show an elicitation dialog. Settled by the operator's run of the prototype in agy 1.5.20 (`.okf/prototypes/mcp-elicitation/` (its README)): agy declares the capability and answers `cancel` about 1 ms later with no dialog. The plan takes that as a warning, not a blocker: O6 makes a cancelled accept name the CLI and the pull request suggestion, and the docs warn Antigravity users.
- agy 1.5.20 may not start a server declared in a project's .agents/mcp_config.json as `uvx --from git+https://github.com/JasperHG90/kmctl@REF#subdirectory=packages/kmctl kmctl mcp`, or may not offer its tools to the agent. This ticket moves the handoff skill to the `new` tool, so an Antigravity user without the server loses /handoff, and `kmctl-thin-cli` removes the CLI verbs on the strength of it. The apm-hands-back/2 spike shows agy 1.4.0 starting okf's server from that file, not a uvx git server. Settled by spike:kmctl-mcp-server/1: agy 1.5.20 started kmaudit's uvx git+ server from a project's .agents/mcp_config.json and offered all 11 of its tools to the agent, and the operator's interactive run in a scratch project whose .agents/mcp_config.json starts kmaudit's server the same way (`uvx --from git+https://github.com/JasperHG90/kmctl@kmaudit-v0.1.0#subdirectory=packages/kmaudit kmaudit mcp`): agy starts it and the agent lists and calls its tools. If agy does not, the server ships for Claude Code only and the handoff skill keeps its CLI path in Antigravity.
