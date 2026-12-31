---
type: plan
title: 'Plan: upgrade-guide-v1-4'
description: A migration guide for kmctl v1.3 to v1.4 that tells users to run kmctl check --fix once and commit its rewrite on its own.
tags:
- plan
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T12:46:06+00:00'
slug: upgrade-guide-v1-4
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# upgrade-guide-v1-4

Relayed from: none

## Intent

kmctl v1.4 ships superseded-records-stand-out (PR #143): the first
`kmctl check --fix` after an upgrade rewrites `.okf/decisions/index.md` and
every deprecated decision record that names its replacement (a top line and
a description prefix). In this repository that was 25 records and the index.
With the pre-commit hook installed, the rewrite lands in whatever commit a
user makes next, mixed with unrelated work. v1.4 also strips HTML comments
on accept and fails a new written record that keeps them (PR #141).

The operator asked for this as a migration step in the release notes. The
release rule (`.claude/rules/releases.md`, a-breaking-release-has-a-guide)
says that step is a guide at `new:docs/how-to/upgrade-from-v1-3-to-v1-4.md`,
which `scripts/release_notes.py` links in the notes' Upgrade section when it
is on main before the real release run. The outcome that shows it worked: the
guide exists on main, `kmctl check` passes, and a release dry run's notes
link it.

## Problems

- P1: Nothing tells a user upgrading to v1.4 that their first check --fix rewrites their decisions index and deprecated records, so the rewrite lands mixed into an unrelated commit.

## Goals

- G1: A user upgrading to v1.4 runs check --fix once and commits its rewrite on its own, before other work.

## Outcomes

### O1: docs/how-to/upgrade-from-v1-3-to-v1-4.md walks the upgrade and the one-off check --fix commit
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `new:docs/how-to/upgrade-from-v1-3-to-v1-4.md`, `docs/how-to/README.md`
- checked by: kmctl check passing with the page indexed, and a release dry run whose notes link it
- seen by: operator

## Could invalidate this plan

- none
