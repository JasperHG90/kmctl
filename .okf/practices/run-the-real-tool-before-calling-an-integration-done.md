---
type: practice
title: "Run the real tool before calling an integration done"
description: "A test suite that encodes the author's assumptions of an external tool cannot catch the author's errors; the real tool's run found every defect the passing loop missed."
tags: [practice]
generated:
  by: process:kmctl/1.4.0
  at: 2026-12-31T20:50:19Z
---

# Run the real tool before calling an integration done

## What happened

The opencode plugin route ([PR #154](https://github.com/JasperHG90/kmctl/pull/154)) was recorded as done after two internal review rounds, a passing test suite and green CI. It then failed four more times under outside eyes:

1. The operator ran it inside a real opencode 2.7.0 session and found **5 defects** — the plugin did not work at all: skills never registered (the registration carried no `content`), the briefing vanished after the first model call, and supporting files were never staged.
2. The fix for one defect grew the version bump set by two files and broke CI: `check_bump_range` replayed today's `set` against the v2.1.0 merge base, which predates those files.
3. The era-aware CI fix itself had a hole: a version PR could add a bump file missing at the base with arbitrary content and still pass.
4. An external review found **8 more defects**, all beyond the default install path: a relative `--dest` creating a broken link, a doctor that cannot read a bare version string, a doctor that always fails for opencode-only users, a partly failed install blocking the next one, `--dest` installs invisible to doctor, freshness keyed to one commit only, and shared payloads conflicting across differently pinned projects.

None of the 5 real-session defects were catchable by the suite that passed: the shim tests' fake editor accepted a skill without `content`, and the fake context reused one system array across calls, hiding the per-call briefing gap. The tests encoded a wrong model of opencode and passed anyway.

## The lesson

- An integration with an external tool is accepted only when the real tool runs it. When it cannot be run, say so and do not mark the work done.
- Test doubles must be built from the tool's actual contract and validated against the real system. A double that accepts what the real system rejects is a defect factory: it launders false confidence.
- Internal green — tests, review rounds, CI — checks internal consistency, so it can only confirm the author's model. A review that shares the author's wrong assumptions cannot find the author's wrong assumptions.
- Test the edges, not the happy path. All 8 review defects sat outside the default install path.
- Before growing a shared set (bump files, configs), check which historical and CI consumers depend on it.

## Evidence

- Commit `2b09584c` ("Fix the five defects a real opencode session found in the plugin route"): all 5 defects existed after the ticket was recorded done; fix 1 added the `content` check to the shim tests' fake editor so the defect cannot pass silently again.
- `scripts/install_opencode.py:266` (relative `--dest` resolves the link to a nested path) and `packages/kmctl/src/kmctl/doctor.py:749` (the version regex requires a leading `v`, but opencode prints `1.1.25`): both reproduced by the operator on the machine.
- CI run 52981338908, `starter` job: refused the replay of `a85df003^1`, which lacked `docs/how-to/install-kmctl-in-opencode.md` and `opencode/kmctl.js`.
- The era-aware skip's hole (review finding 5): `scripts/release.py` skipped any file missing at the base, so a version PR adding one with arbitrary content passed.
