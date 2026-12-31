---
type: eval
title: 'Eval: single-upgrade-guide'
description: 'Definition of done for single-upgrade-guide: 3 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-03T10:34:43+00:00'
slug: single-upgrade-guide
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: 376c11239388dc26a7f8d3ff0b746e297a69ad3ec3eb2e7fbe9831bececb59ed
  at: '2026-12-03T10:34:43+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: docs/how-to/upgrade-from-v0-18-to-v1-0.md takes a v0.18 repository to v1.0.0: it installs the CLI at v1.0.0, uninstalls kmctl's package with apm-cli==0.33.0 and installs with apm-cli==0.39.3, runs kmctl init and never tells the reader to run kmctl update, lists exactly the verbs kmctl --help shows, names each skill and the agent the package dropped, and says handoffs are gone and to delete .okf/handoffs/.
  Fails when: the guide tells the reader to run kmctl update, installs with APM 0.33.0, omits the 0.33.0 uninstall or the 0.39.3 install, lists a verb kmctl --help does not show or misses one it does, or misses a dropped skill or the handoff removal
- r2: docs/how-to/ holds one upgrade guide for kmctl, and no tracked file outside the loop's records and decision records names upgrade-from-v1-0-to-v2-0 or upgrade-from-v2-0-to-v2-1; doctor's fix line for an APM 0.33.0 install names the one guide.
  Fails when: another kmctl upgrade guide exists in docs/how-to/, a live file names a deleted guide, or doctor's fix line names a deleted guide
- r3: .github/release-notes/v1.0.0.md's Upgrade section links only the one guide, on main, and no release notes file exists for the withdrawn 2.x releases.
  Fails when: the v1.0.0 notes link a deleted guide or link the guide at a tag, or a v2.x notes file exists
