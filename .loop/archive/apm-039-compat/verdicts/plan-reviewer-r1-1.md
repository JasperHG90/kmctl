---
type: verdict
title: 'Verdict: apm-039-compat plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of apm-039-compat: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T08:37:12+00:00'
slug: apm-039-compat
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

Fail. Spikes 3, 4 and 5 answer R3, R2 and R1 for the cases they ran, and their
stdout supports what they claim. Four things need fixing: O2 cannot ship alone
under the 0.33.0 pin (p1); the plan raises the lowest APM kmctl works with without
saying so (p2); user scope with a CLAUDE_CONFIG_DIR other than $HOME/.claude has
not been tested (p3); O3's touches leave out test_doctor.py (p4).

## Checked

- A real git install of kmctl v1.0.0 with APM 0.39.3: the lock (lockfile_version 4)
  still has name, virtual_path, resolved_ref, deployed_files and
  deployed_file_hashes, which is all LockDependency reads. repo_url comes back
  lowercased, but kmctl_package matches on name and virtual_path.
- APM 0.33.0 with the root-level script hook: accepted and deployed, so O1 can
  ship alone.
- APM 0.33.0 with `skills: ["*"]` on okf-skills: zero skills deployed.
- Spikes 3, 4 and 5: README outcome, stdout, stderr, run.json.

## Findings

- p1: O2 needs the 0.39.3 pin; its facts say it ships alone.
- p2: the APM floor rises from "0.33.0 or later" to an unstated version.
- p3: CLAUDE_CONFIG_DIR other than $HOME/.claude at -g scope is unsettled; needs a
  spike or operator acceptance.
- p4: O3 touches miss packages/kmctl/tests/test_doctor.py.

## Notes

Under 0.39.3, okf's Stop hook in .agents/hooks.json is
`./hooks/okf-skills/hooks/okf-stop-check.sh`, relative to .agents/. That is the
fix antigravity.py's docstring waits for. So drop_apm_okf_stop and doctor's
antigravity.apm-hooks check (APM_OKF_STOP, the old root-path form) no longer
match anything. Decide whether to retire them. The doctor hook check also has to
accept APM's rewritten command, which does not contain HOOK_MARK "kmctl briefing";
the plan already plans for that. .okf/architecture/overview.md and ADRs 0014/0021
name 0.33.0. The first needs an update. The ADRs need correction lines.
