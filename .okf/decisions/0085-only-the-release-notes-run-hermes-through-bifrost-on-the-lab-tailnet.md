---
type: decision
title: "ADR 0085: Only the release notes run Hermes, through Bifrost on the lab tailnet"
description: "The /hermes and issue-triage workflows are removed; the Release run reaches Hermes through Bifrost on the lab tailnet, as the audit does."
tags: [decision]
generated:
  by: process:kmctl/1.1.0
  at: 2026-12-04T18:54:11Z
status: stable
related:
  - /decisions/0035-kmctl-s-repository-answers-and-triages-with-hermes.md
  - /decisions/0064-the-audit-job-reaches-bifrost-over-the-lab-tailnet.md
sources:
  - resource: ".github/workflows/release.yml"
verified:
  - by: human:JasperHG90
    at: 2026-12-04T19:25:41Z
---

# ADR 0085: Only the release notes run Hermes, through Bifrost on the lab tailnet

> The ban on a Vault login in the release notes job is superseded by [ADR 0089](0089-ci-s-model-calls-sign-in-to-agentgateway-with-a-one-hour-token-from-vault.md) on 2026-12-16.

## Context

ADR 0035 runs Hermes three ways: `/hermes` answers, issue triage, and the
release notes rewrite. All three read the `OLLAMA_API_KEY` secret, and the
repository has no such secret. Every run failed with "No LLM provider
configured". The release step has `continue-on-error`, so the draft notes
always won and nobody noticed. The knowledge audit already reaches a model
through the operator's Bifrost gateway on the lab tailnet (ADR 0064).

### Who this affects

The operator, who cuts releases and reads issues; contributors, who no
longer get a triage comment or a `/hermes` answer.

## Decision

We remove the `/hermes` and issue-triage workflows. The Release run's notes
job joins the lab tailnet with lab-auth, with no Vault role, and calls
Hermes through Bifrost with the audit's virtual key.

Only people with write access start a release, and the job runs only the
workflow's own code, so it can sit on the lab network. Issues and comments
come from anyone with a GitHub account, and their text would drive an agent
on the tailnet. We rejected moving all three onto the tailnet for that
reason. We rejected an Ollama Cloud key for the two
issue agents because nobody used them while they were broken.

- The release notes job **MUST** reach the model through Bifrost on the lab
  tailnet, in the `lab` Environment.
- lab-auth in that job **MUST NOT** log in to Vault.
- The Hermes step **MUST** run with `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and
  `ACTIONS_ID_TOKEN_REQUEST_URL` blank, so the Hermes action cannot ask for an
  OIDC token, as ADR 0064 asks of the audit's agent.
- A job that joins the lab tailnet **MUST NOT** let text from an issue or a
  comment drive an agent with tools.
- The notes job **SHOULD** keep every Hermes tool off.

## Consequences

### What becomes easier

- The release notes get Hermes' rewrite, checked by
  `scripts/hermes_release_notes.py`, instead of the raw draft.
- One gateway and one key serve every model call in CI.
- Two workflows, two prompts, a script and a skills copy are gone.

### What becomes harder

- Nobody triages a new issue automatically, and `/hermes` no longer answers.
- The rewrite needs the lab tailnet and Bifrost up; when either is down, the
  release still goes out, with the draft notes.

### Risks we accept

- The notes job joins the tailnet. A crafted commit subject reaches Hermes
  in the draft, and with every tool off it can do little with that.
- The Hermes action, though pinned by commit, installs packages from PyPI
  and runs actions it pins only by tag, on a runner inside the tailnet; a
  hijacked one could reach the lab's HTTPS edge, though not the OIDC token.
- The Draft the notes step runs this repository's own script with the job's
  OIDC token in reach.
- `AUDIT_API_KEY` now serves two workflows, so its name says less than it
  does.

## Revisit when

- Issues arrive often enough that triage would save the operator time.
- Bifrost or the lab tailnet goes away.

## Supersedes

- The `/hermes` answers and issue triage of [ADR 0035](0035-kmctl-s-repository-answers-and-triages-with-hermes.md), and its `OLLAMA_API_KEY` secret for the release notes.

## Corrections

- 2026-12-16: the lab replaced Bifrost with agentgateway, so the release notes
  job reaches the model through agentgateway, at
  `https://agentgateway.lab.orangecluster.nl/v1`. The lab tailnet and
  the `lab` Environment stay as decided.
- 2027-01-01: the release notes job logs in to Vault as `kmctl-release` and mints its own one-hour gateway token. It uses no `AUDIT_API_KEY` and shares no key with the audit ([ADR 0089](0089-ci-s-model-calls-sign-in-to-agentgateway-with-a-one-hour-token-from-vault.md)).
