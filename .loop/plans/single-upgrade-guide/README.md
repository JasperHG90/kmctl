---
type: plan
title: 'Plan: single-upgrade-guide'
description: Fold the three upgrade guides into one that takes a v0.18 repository to kmctl v1.0.0, and point everything at it.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-03T10:21:21+00:00'
slug: single-upgrade-guide
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# single-upgrade-guide

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none

## Intent

kmctl v1.0.0 is the old 2.2.0 re-released, but a v0.18 user still has to
follow three guides written for releases that no longer exist, and the
first one tells them to run `kmctl update`, which v1.0.0 does not have, and
to install with APM 0.33.0, which v1.0.0 cannot move to in place. This
ticket folds `docs/how-to/upgrade-from-v1-0-to-v2-0.md` and
`docs/how-to/upgrade-from-v2-0-to-v2-1.md` into
`docs/how-to/upgrade-from-v0-18-to-v1-0.md`, so one guide takes a v0.18
repository to v1.0.0, deletes the other two, and points everything that
named them at the one guide: docs, `packages/kmctl/README.md`, doctor's fix
line (`packages/kmctl/src/kmctl/plugin.py`'s `SWITCH_PAGE`) and its help
text in `packages/kmctl/src/kmctl/__init__.py`, the architecture page, and
the v1.0.0 release notes, committed and published. It shows it worked when
`docs/how-to/` holds one upgrade guide whose every step works on v1.0.0, and
no live file names the deleted two.

The guide describes v1.0.0 as tagged. The starter's suggest and install
jobs landed after the tag (#124), so the guide does not name them; the
next release's notes do. The v1.0.0 CLI's doctor fix line for an APM
0.33.0 install links `upgrade-from-v1-0-to-v2-0.md` on main, so once this
lands that link is dead for v1.0.0 users until the next release ships the
new `SWITCH_PAGE`. The operator asked for a single guide, so no stub stays
at the old path; a patch release after this lands closes the gap.

## Problems

- P1: The v0.18 guide describes the withdrawn 1.0: `kmctl update`, APM 0.33.0, one CI pin, and a `--help` list with `update`.
- P2: The APM switch, the dropped skills and the handoff removal sit in two guides named for withdrawn versions 2.0 and 2.1, which docs, doctor and the v1.0.0 notes link.
- P3: The release notes for the withdrawn 2.0.0, 2.1.0 and 2.2.0 are still committed under `.github/release-notes/`.

## Goals

- G1: A v0.18 repository reaches v1.0.0 by following one guide.

## Outcomes

### O1: One guide takes a v0.18 repository to v1.0.0
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `docs/how-to/upgrade-from-v0-18-to-v1-0.md`, `new:tests/test_upgrade_guide.py`, `tests/test_skills.py`
- checked by: tests in tests/test_upgrade_guide.py: the guide runs APM 0.33.0's uninstall and 0.39.3's install, tells the reader to run `kmctl init` and never `kmctl update`, lists exactly the verbs `kmctl --help` shows, and names each dropped skill and the handoff removal
- seen by: operator

### O2: The two v2 guides are gone and nothing live links them
- kind: behaviour
- goal: G1
- fixes: P2
- needs: O1, O3
- touches: `docs/how-to/upgrade-from-v1-0-to-v2-0.md`, `docs/how-to/upgrade-from-v2-0-to-v2-1.md`, `docs/how-to/install-kmctl-with-apm.md`, `docs/how-to/install-the-plugin-and-the-ci-action.md`, `docs/how-to/start-a-repository-with-kmctl-starter.md`, `docs/reference/commands.md`, `packages/kmctl/README.md`, `packages/kmctl/src/kmctl/plugin.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/tests/test_doctor.py`, `tests/test_handoffs_gone.py`, `.okf/architecture/overview.md`, `.okf/decisions/0005-audits-report-only.md`, `.okf/decisions/0079-kmctl-installs-with-apm-install-then-kmctl-init.md`
- checked by: a test in tests/test_upgrade_guide.py that `docs/how-to/` holds one upgrade guide and that git grep finds neither deleted name outside the loop's records and decision records; doctor's tests expect the fix line to name the one guide
- seen by: operator

### O3: The v1.0.0 notes link the one guide and the withdrawn notes are gone
- kind: behaviour
- goal: G1
- fixes: P3
- needs: O1
- touches: `.github/release-notes/v1.0.0.md`, `.github/release-notes/v2.0.0.md`, `.github/release-notes/v2.1.0.md`, `.github/release-notes/v2.2.0.md`
- checked by: a test in tests/test_upgrade_guide.py that the v1.0.0 notes link only the one guide, on main, and that no notes file exists for 2.x; the published Release is edited with gh release edit after merge
- seen by: operator

## Could invalidate this plan

- none
