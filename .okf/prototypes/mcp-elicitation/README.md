---
type: prototype
title: "MCP elicitation"
description: "Whether Claude Code supports MCP elicitation, so a kmctl accept tool can ask the person directly and the agent cannot accept on its own."
tags: [prototype]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T11:31:12Z
---

# MCP elicitation

## Question

Can a kmctl `accept` MCP tool ask the person directly, through MCP
elicitation, so that the agent cannot accept a decision on its own? This
needs two things: Claude Code supports elicitation, and the agent can't
answer for the person.

## Method

`server.py` is a stdio MCP server built on the `mcp` SDK 2.3.0, the version
kmaudit uses. It has one tool, `accept_decision`, that asks "Accept decision
N under your name?" with a yes/no form. `run.sh` starts Claude Code 2.1.332
headless (`claude -p`) with only that server, asks it to call the tool, and
prints `events.jsonl`. The server writes what Claude Code declared and the
answer it got to that file.

## Results

- Claude Code declares the `elicitation` capability, with both `form` and
  `url` (`events-headless.jsonl`).
- Claude Code and the SDK agreed on MCP 2026-07-28. That version forbids
  server-to-client requests, so `ctx.elicit()` called inside a tool fails
  with `NoBackChannelError`. The working form is a resolver that returns
  `Elicit(...)` (`mcp.server.mcpserver.Resolve`): the tool returns an
  `InputRequiredResult`, and Claude Code calls it again with the answer.
- Headless, Claude Code answered `cancel` 8 ms after the question, with no
  person present. The model never saw the form and could not answer
  `accept`.
- Interactive (`claude --mcp-config mcp.json`, then "call accept_decision
  with 0061"): Claude Code showed "MCP server elicit-spike requests your
  input" with the question, a checkbox and Accept / Decline (`dialog.png`).
  The person answered 31 s later, and the tool got `accept` with
  `{"accept": true}` (`events-interactive.jsonl`). The model waited and
  had no part in the answer.
- The form shows a checkbox and an Accept button. A person can press
  Accept with the box unticked and send `accept` with `{"accept": false}`.

- Antigravity (agy 1.5.20, 2026-11-30): the same `server.py`, registered
  with `agy mcp add elicit-spike uv -- run --project <repo> --package
  kmaudit python server.py`, then an interactive `agy` session asked to
  "call accept_decision with 0061". agy declared the `elicitation`
  capability (`form` and `url`), asked the tool twice, and answered
  `cancel` 1 ms after the second ask, with no dialog shown. The tool's
  result reached the agent, which reported `action=cancel data=None` to
  the person (`events-agy.jsonl`). So agy calls the tool back with
  `cancel`; it never shows the person a form.

## Conclusion

Elicitation works in Claude Code 2.1.332, and only the person can
answer it (agy 1.5.20 declares it but cancels at once, without a dialog): interactive sessions show a dialog, and headless runs cancel.
A kmctl `accept` tool can rely on it, with three conditions:

- It asks through a `Resolve`/`Elicit` resolver, not `ctx.elicit()`, which
  fails on MCP 2026-07-28.
- It accepts only on the `accept` action, and its form has no checkbox
  that can contradict the button. A form with only the identity field,
  `human:<github-login>`, filled in by default, does both jobs.
- A client without the `elicitation` capability gets a refusal, never a
  silent accept.
- Its result says what it wrote: the file, the new status and the
  `verified` entry. The spike's tool returned only `action=accept`, so the
  agent could not tell the person whether anything had changed.
