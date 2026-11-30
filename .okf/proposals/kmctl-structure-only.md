---
type: proposal
title: "kmctl structure only"
description: "Cut kmctl to structure and one named acceptance: drop verify, the summary ack and log writes; accept a decision by a suggested change, an MCP tool behind elicitation, or the CLI; a stricter decision bar."
tags: [proposal]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T11:46:53Z
---

# kmctl structure only

Background: PR #89 (`gh pr view 89`, `.okf/proposals/kmctl-helps-write-knowledge-and-checks-only-its-structure.md` on branch `proposal/structure-only`) proposed cutting kmctl's ceremony. The team agreed (speed and confusion complaints); the maintainer (Jasper) kept one thing: a named person accepts each decision. Two adversarial reviews and two spikes shaped what follows. Everything below is decided by the maintainer; planners do not relitigate it.

## Decided by the maintainer
1. Drop `kmctl verify` (per-page verification), `kmctl summary ack`, `.okf/.acks/`, and the summary freshness check (warning and CI failure). The summary stays, best-effort: the agent updates it when a change makes it wrong.
2. kmctl stops appending to `.okf/log.md` (git is the log; it caused merge conflicts). Existing log files are left alone. `log.md` is an OKF reserved name, not kmctl's.
3. `review due` keeps existing, using the docs/ convention for every page (`review_due.py:19-22`): a missing `verified` entry is not a reason, and sources/edits are compared with the newest `verified` commit or, with none, the page's own last commit. An edit clears it. It is no longer shown in the briefing or failed in CI; it becomes an MCP tool (and stays in the CLI).
4. Accepting a draft decision writes `status: stable` plus a `verified` entry `{by: human:<github-login>, at}` (OKF field). The author may accept their own decision. No log line.
5. Acceptance surfaces (all through one library function in kmctl, same bytes written):
   - The kmctl CI action's PR comment (ADR 0060's agent/comment) posts a GitHub suggested change on each draft decision the PR adds or edits: the `status: draft` line becomes `status: stable` + `verified` naming the PR author, with a link to the rendered file at the head commit. The person clicks "Commit suggestion". Spike: `.okf/prototypes/accept-by-suggestion/` (works: commit authored by the person, starts CI, record valid).
   - The draft check (`check_drafts`, `checks.py:688`, action input `drafts: fail-when-ready`) must look only at drafts the PR adds or edits, since a suggestion can only target lines in the PR's diff.
   - An MCP `accept` tool that asks the person via MCP elicitation. Spike: `.okf/prototypes/mcp-elicitation/` (works in Claude Code 2.1.332 on MCP 2026-07-28 only through a `Resolve`/`Elicit` resolver, not `ctx.elicit()`; headless cancels; the agent cannot answer). Accept only on the `accept` action; no checkbox that can contradict the button; a client without the elicitation capability gets a refusal; the result says what it wrote (file, status, verified entry).
   - A thin CLI `kmctl accept` for a person who wants to do it by hand.
   - No `/accept` slash-command action that pushes a bot commit.
   - Branch protection is the user's choice; the docs say how to require the check.
6. Rules rewritten. Decision-record bar: write one only when the choice changes how the team builds software AND no code or lint already enforces it. Procedure and code-level detail go to skills and lints, not decisions. A Correction is only for a decision whose substance proved wrong. The body of an accepted decision is not rewritten (already the rule; at most a report-only CI note, never a `kmctl check` error). The same sentence goes in a docs/ how-to for people.
7. MCP server for agents: stdio, started as `kmctl mcp` from the same package, built like kmaudit's (`mcp>=2.3.0`, `mcp.server.mcpserver.MCPServer`, ADR 0043). A handful of tools: new (decision/practice/proposal/prototype with number + index line), accept (elicitation), supersede, mv, check, review due. The CLI stays thin for people and scripts: `init`, `update`, `doctor`, `plugin patch`, `check` (pre-commit/CI), `briefing` (the SessionStart hook), `accept` and `mcp`. `new`, `mv`, `decision supersede`, `review due`, `handoffs`, `schema` and `decision candidates` become MCP tools only (ticket `kmctl-thin-cli`); whether `decision candidates` is kept at all is still open. Installed and run from the git URL (`uvx --from git+https://github.com/JasperHG90/kmctl@<ref> ...`), not PyPI. The SessionStart briefing stays a hook (invariant I1: one hook). No Stop hook. Everything works in Claude Code and Antigravity (agy); in a client without elicitation, the MCP accept tool refuses and points to `kmctl accept` or the PR suggestion. Whether `kmctl plugin patch` is still needed is checked in `kmctl-thin-cli`.
8. Order: cut ceremony first (accept writes `verified` in the same ticket, so no gap without a name), then accept-by-suggestion, then MCP. The decision-bar rules rewrite is independent.

## Superseded or changed ADRs (to be written as new decisions in the ticket that acts)
verify: 0023, 0055, 0059. ack/summary: 0027 (changes), 0048, 0056, 0054, 0058. drafts/accept: 0050 (changes: PR-scoped, suggestion), 0052. briefing/hook: 0029 (names ack and review due). log: the okf-bundle rule "the log records lifecycle events only". Install: 0026 (git URL / uvx) where touched.
