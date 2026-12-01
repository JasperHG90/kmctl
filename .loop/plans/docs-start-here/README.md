---
type: plan
title: 'Plan: docs-start-here'
description: One page in docs/ for people who use kmctl that says how to install it, what the agent captures on its own, and what the person does at each point, linked first from docs/README.md.
slug: docs-start-here
epic: kmctl-structure-only
depends_on: []
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-12-01T11:02:27+00:00'
---

# docs-start-here

Relayed from: the operator, on 2026-12-01: "draft a one-page doc for users:
how to install, how decisions & docs are captured. What is expected of them
at what point etc."

## Intent

The user docs are thorough but long: the install how-to with the CI action
alone runs 5,645 words, and no page gives the whole picture at once. Add
`new:docs/start-here.md`, about 800 words: install in six steps (the CLI,
the apm.yml entry, apm install then kmctl update, kmctl doctor, a new
session, the CI jobs), what the agent captures unasked (draft decisions
under the bar, docs pages with sources, the rest of .okf/), a table of what
the person does at each point (session, a draft shown, draft and ready pull
request, merge, review due), and the two rules every path holds (only the
person accepts; only a filled-in record can be accepted). It links down to
the explainer, the decision-records reference and the MCP tools reference.

`docs/README.md` lists any page outside the four Diataxis folders (the
docs-layout rule); it links this page first. kmctl's README
(`packages/kmctl/README.md`) links it too, because `test_docs.py`'s
`test_readme_install_and_links` requires that README to link every
non-kmaudit page in `docs/`. Step 6 says the CI workflow's pull_request
types must include `ready_for_review`. The page carries
`description`, `stale_after` and `sources` front matter naming the code
whose behaviour it states, so review_due lists it when that code changes.

It worked when the page exists, `docs/README.md` links it, `kmctl check`
passes, the page names only CLI verbs and MCP tools that exist, and every
claim matches current behaviour.

## Problems

- P1: No single page tells a person how to install kmctl and what they do at each point

## Goals

- G1: A person can learn kmctl's whole workflow from one page

## Outcomes

### O1: docs/start-here.md covers install, capture and the person's steps, linked from docs/README.md
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `new:docs/start-here.md`, `docs/README.md`, `packages/kmctl/README.md`
- checked by: kmctl check passes; a test that docs/README.md links start-here.md and that the page names only existing CLI verbs; a reviewer reads each claim against the code
- seen by: operator

## Could invalidate this plan

- none
