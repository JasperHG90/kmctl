---
type: eval
title: 'Eval: kmctl-mcp-server'
description: 'Definition of done for kmctl-mcp-server: 9 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T20:55:02+00:00'
slug: kmctl-mcp-server
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: b1ccc1dc0607863125b183d77acc9c4fa27a5f6385c3c60c49885d3d37e48ad9
  at: '2026-11-30T20:55:02+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl mcp serves over stdio exactly the tools new, accept, supersede, mv, check, review_due, handoffs, schema and decisions; each tool's result matches the CLI verb's --json on the same fixture repository (for new, the same bytes and index line for each kind); a handoff with no key updates in place when CLAUDE_CODE_SESSION_ID is set in the server's environment and is a new file when it is not; an empty key is refused; a refusal is a tool error starting refused: that names the fix; kmctl --help does not import mcp.
  Fails when: the tool list differs, any tool's result differs from the CLI's, a handoff key case behaves otherwise, a refusal lacks the fix, or kmctl --help imports mcp
- r2: The accept tool writes only when the person answers accept in an elicitation dialog whose message quotes the record's Decision sentence (or its description for an old record) and whose form holds the identity field alone; the tool takes no identity argument; decline and cancel leave the file unchanged and say nothing was written; a successful accept's result names the file, status and verified entry.
  Fails when: a write happens without accept, the dialog misquotes the record, the form has a boolean or the tool an identity argument, or the result does not name what it wrote
- r3: A client without the elicitation capability gets a refused: tool error from accept that names kmctl decision accept N and the pull request suggestion, with the file unchanged, while every other tool still works; a client that declares elicitation and cancels at once, as agy does, gets a result saying nothing was written and naming the same two routes; the accept tool's description and the server's instructions name both routes.
  Fails when: either client gets a write, a missing route, or a verb kmctl --help does not list, or another tool fails for the no-elicitation client
- r4: The decisions tool lists every record's number, title, status and description, filters to drafts on status draft, and names for each draft the accept tool, the CLI accept verb with its number and the pull request suggestion.
  Fails when: a record is missing, the filter lets a non-draft through, or a draft lacks a route
- r5: kmctl's APM package declares the server in the shared package with args naming @v<version>#subdirectory=packages/kmctl and kmctl mcp; release.py set rewrites the tag; kmctl doctor checks the server for Claude Code and Antigravity and names the apm install fix when it is missing; invariant I1 (one SessionStart hook) still holds.
  Fails when: the declaration or tag is wrong, release.py leaves the tag, doctor misses a missing server, or I1 fails
- r6: The briefing and both rule copies route agents to okf's search_concepts, read_concept and get_neighbors to read, kmctl's decisions to find open drafts and kmctl's tools to write; the briefing stays under its 500-token budget; the Antigravity rule copy is in sync.
  Fails when: the routing misses a tool, the budget test fails, or the sync check fails
- r7: A reference page lists every tool the server lists; the explainer names the dialog for accepting and the review_due tool; the reference page and the explainer warn Antigravity users that no dialog shows and to use kmctl decision accept or the pull request suggestion; a new decision record names the MCP surface; kmctl check passes.
  Fails when: a tool is missing from the reference page, the warning or dialog line is missing, or kmctl check fails
- r9: Superseding writes, as the new record's last section, '## Supersedes' with one bullet '- [ADR N](file): <reason>.' per superseded record (or '- The <part> of [ADR N](file): <reason>.'), and a dated 'superseded by' line under the old record's ## Corrections; the MCP supersede tool requires the reason; kmctl check fails on a Supersedes bullet whose link does not resolve or whose record is not deprecated; the index marker reads the new line; ADRs 0066 to 0072 list what they supersede in that section only.
  Fails when: the section or bullet form differs, the tool accepts no reason, a broken or non-deprecated Supersedes link passes kmctl check, the index loses a marker, or one of ADRs 0066 to 0072 says 'supersedes' anywhere else in its body
- r8 (judgment): In an interactive Claude Code session, asking the agent to accept a draft shows the dialog and only the person's Accept writes the record; the by-hand run is recorded in the build notes.
  Fails when: no by-hand run is recorded, or it shows a write without the person's answer
