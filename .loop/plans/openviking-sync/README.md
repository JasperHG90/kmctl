---
type: plan
title: 'Plan: openviking-sync'
description: Mirror docs/ and .okf/ into OpenViking from a workflow on main.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-05T08:15:39+00:00'
slug: openviking-sync
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# openviking-sync

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

Add `new:.github/workflows/openviking-sync.yaml`, copied from
loop-engineering-harness's workflow of the same name: on a push to main that
touches `docs/` or `.okf/`, and by hand, it joins the lab with lab-auth under
Vault role `kmctl-openviking-sync` and mirrors both folders into the
`JasperHG90/kmctl/` prefix of the ov-sync bucket, which OpenViking reads. Both
localstack actions are pinned to localstack main `92cc297`, whose own
openviking-sync run passed on 2026-12-04. It worked when the workflow parses,
names that role, and never runs on a pull request. The first green run waits
on the operator onboarding kmctl in localstack (its onboard-repo skill), which
is outside this repository.

## Problems

- P1: kmctl's docs and knowledge bundle never reach OpenViking, so agents searching it do not find them.

## Goals

- G1: Agents working through OpenViking can read kmctl's current docs and `.okf/` bundle.

## Outcomes

### O1: A push to main that changes docs or the bundle mirrors them to the ov-sync bucket
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `new:.github/workflows/openviking-sync.yaml`
- checked by: a check that the workflow parses, triggers only on push to main (docs and .okf paths) and workflow_dispatch, uses environment lab, and passes vault-role kmctl-openviking-sync
- seen by: operator

## Could invalidate this plan

- none
