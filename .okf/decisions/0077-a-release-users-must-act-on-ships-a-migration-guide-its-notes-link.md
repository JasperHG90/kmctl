---
type: decision
title: "ADR 0077: A release users must act on ships a migration guide its notes link"
description: "Every release note has an Upgrade section; a release that breaks a setup ships docs/how-to/upgrade-from-vA-B-to-vX-Y.md, which the notes link."
tags: [decision]
generated:
  by: process:kmctl/1.0.0
  at: 2026-12-01T21:34:40Z
status: stable
sources:
  - resource: "scripts/release_notes.py"
  - resource: ".github/release-notes.md"
  - resource: ".github/release-notes-kmaudit.md"
verified:
  - by: human:JasperHG90
    at: 2026-12-02T08:08:08Z
---

# ADR 0077: A release users must act on ships a migration guide its notes link

<!-- Write for a teammate who has 30 seconds. Use short words and the active voice. Use a plain word where one works, not jargon. Do not hedge. Put one idea in each sentence. The title is the decision as a sentence. Keep the body to 200 words and the description to 25: kmctl check warns past those, and again past 400 and 40. Put detail in a linked prototype or the pull request. -->

## Context

v1.0.0 removed CLI verbs and action inputs. Its notes listed the changes but
never said what a user had to do, and the upgrade guide came after the
release.

## Decision

We chose an Upgrade section in every release's notes, which links a
migration guide in `docs/how-to/` when the release changes something users
must act on, over a hand-written breaking-changes list in the notes, because
a guide is a docs page that lands on main before the release and stays
findable after it.

Also rejected: a section only in major releases, because a minor release can
break a setup too.

## Consequences

- `scripts/release_notes.py` links `docs/how-to/upgrade-from-vA-B-to-vX-Y.md`
  (kmaudit's pages start `kmaudit-`), A.B being the last final release, when
  it exists at the commit the notes read.
- The release skill lists what users must change before a minor or major run,
  and the guide merges first.
- Without a guide the notes say the standard steps are enough, so the
  version pull request's reviewer checks that claim.

<!-- When this record replaces another, the supersede tool adds a last ## Supersedes section; do not write it by hand. Once the record is accepted, a stale fact gets a dated line under ## Corrections: - YYYY-MM-DD: <fact>. -->
