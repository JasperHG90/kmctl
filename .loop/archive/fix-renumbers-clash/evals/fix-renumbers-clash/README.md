---
type: eval
title: 'Eval: fix-renumbers-clash'
description: 'Definition of done for fix-renumbers-clash: 6 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T19:54:22+00:00'
slug: fix-renumbers-clash
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 8851e54de3cfd45114665b38cab6651e3eb6e340db1383a9939593fa97553d62
  at: '2026-12-02T19:54:22+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: Before the base is merged in, kmctl check --fix --base REF moves the branch's decision record whose number REF gave to another file to the next number free on both sides, rewrites its ADR title, heading and the links to it, and exits 0.
  Fails when: the record keeps its number, its title, heading or a link to it still says the old number or path, or the command exits nonzero
- r2: After the base is merged in (two records in one tree share the number), kmctl check --fix --base REF moves the record REF lacks and leaves REF's record alone, and exits 0.
  Fails when: REF's record moves, the branch's record keeps the number, or the command exits nonzero
- r3: A clash kmctl cannot attribute to one side (both records new on the branch, or no --base) is left unmoved by --fix and still fails with the mv call in the finding.
  Fails when: either record is renamed, or the check exits 0
- r4: kmctl check --fix prints each file the renumber moved or rewrote, and the MCP check tool with fix and base does the same move and lists them in fixed.
  Fails when: the CLI output or the tool's fixed list leaves out the moved record, or the tool does not move it
- r5: A how-to page in docs/how-to/ tells a team to turn on GitHub's 'Require branches to be up to date before merging', names the CI check with --base and the kmctl check --fix --base origin/main fix, and kmctl check passes with it.
  Fails when: the page is missing, leaves out the setting, the --base check or the fix command, or kmctl check fails
- r6: The check command's help and the MCP tool's description say --fix now renumbers a clashing decision with --base, and the gates pass.
  Fails when: the help still says --fix changes no other file, or just lint or just test fails
