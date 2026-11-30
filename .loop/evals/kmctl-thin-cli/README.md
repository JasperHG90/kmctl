---
type: eval
title: 'Eval: kmctl-thin-cli'
description: 'Definition of done for kmctl-thin-cli: 7 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T23:50:06+00:00'
slug: kmctl-thin-cli
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: e29d4118ebf96fa39a86458a8077e10abd6f286f3d38c756e99e8ab45074812c
  at: '2026-11-30T23:50:06+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: kmctl --help lists exactly init, update, check, briefing, accept, mcp and doctor; every removed verb (new, mv, decision, review, handoffs, schema, summary, verify, plugin) exits 2 with No such command; kmctl accept NUMBER writes what kmctl decision accept wrote.
  Fails when: kmctl --help lists any other command or misses one, a removed verb runs, or kmctl accept writes different bytes
- r2: A candidates MCP tool returns what candidates.py returns, with and without since.
  Fails when: the tool is missing from the server or its result differs from the library's
- r3: No shipped surface (kmctl's src, its APM package except dated evals/results.md, action/, action.yml, starter/, docs/, packages/kmctl/README.md, .claude/rules/) names a removed verb as a command, plugin patch included; the briefing stays under its token budget and names the MCP tools; check's clash message names the mv tool.
  Fails when: the grep test finds any removed verb named as a command, the briefing budget test fails, or the clash message names kmctl mv
- r4: kmctl plugin patch is gone: no .agents/plugins/kmctl/ is written and the package ships no agy Stop wrapper; kmctl update removes APM's broken okf Stop handler from .agents/hooks.json and nothing else, and removes what patch left (.agents/plugins/kmctl/, the OpenCode files) and nothing else; its help names the drop condition; doctor reports the handler when present; the starter's install and install-frozen recipes run apm install then kmctl update.
  Fails when: any of those tests fails, or the starter still names plugin patch
- r5: OpenCode is no longer a target: opencode.py and its test are gone, HARNESSES is claude and antigravity, and kmctl's docs, starter and README name no OpenCode; in kmctl's src only the update tidy step (plugin.py) and the kmctl update help that describes it name OpenCode, because r4 requires update to remove the OpenCode files an older plugin patch left
  Fails when: packages/kmctl/src/kmctl/opencode.py exists, HARNESSES holds opencode, a grep finds OpenCode in docs/, starter/ or packages/kmctl/README.md, or a src file other than plugin.py and __init__.py names it
- r6: The shipped skills call the MCP tools; in Antigravity, which has no kmctl-auditor agent, the audit skill does its review step itself; the knowledge rules name the MCP tools, kmctl accept and the decisions tool; the Antigravity rule copy is in sync.
  Fails when: a skill test fails, the audit skill does not name both paths, or the sync check fails
- r7 (judgment): Each changed skill's evals are rerun in Claude Code through skill-creator against this tree (kmctl mcp served from the checkout by a project .mcp.json), with results recorded beside the old ones; the by-hand agy run of the audit skill is listed as an operator check on the acceptance page, since agy cannot run headless without widened permissions; a decision record, the manifesto and the overview diagram describe the thin CLI and the MCP tools, and every verb in the diagram's Depicts list resolves to a kept CLI verb or an MCP tool.
  Fails when: a changed skill with evals has no new Claude Code results, the agy audit run is neither recorded nor listed on the acceptance page, the record is missing, or a Depicts verb does not resolve
