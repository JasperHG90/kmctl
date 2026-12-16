---
type: decision
title: "ADR 0064: The audit job reaches Bifrost over the lab tailnet"
description: "The audit job joins the lab tailnet through localstack's lab-auth action, with only an OIDC token and no Vault login, and the agent calls DeepSeek through the Bifrost gateway with a key made for this repository."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-29T17:38:48Z
status: stable
sources:
  - resource: ".github/workflows/knowledge-audit.yml"
verified:
  - by: human:jasper
    at: 2026-11-30T06:42:35Z
---

# ADR 0064: The audit job reaches Bifrost over the lab tailnet

> The virtual key in `AUDIT_API_KEY` is superseded by [ADR 0089](0089-ci-s-model-calls-sign-in-to-agentgateway-with-a-one-hour-token-from-vault.md) on 2026-12-16.

## Context

The audit called DeepSeek V4.1 Flash on Ollama Cloud with an Ollama key in
the `AUDIT_API_KEY` secret. The operator wants it to go through their own
Bifrost gateway instead, at `bifrost.lab.orangecluster.nl`, which only the
lab tailnet reaches. localstack's `lab-auth` action puts a job on that
tailnet as an ephemeral `tag:ci` node, which may reach the lab's HTTPS edge
and nothing else.

`lab-auth` also logged in to Vault, with a role bound to one branch. The
audit runs on the pull request's branch
([ADR 0061](0061-the-reread-runs-on-demand-on-a-ready-pull-request.md)), so
that login would refuse it. localstack made `vault-role` optional (its ADR
0035): left out, the action joins the tailnet and logs in to nothing.

## Decision

- The audit job runs in the `lab` GitHub Environment with
  `permissions: id-token: write`, and calls `lab-auth` at a pinned commit with
  no `vault-role` before the agent runs. The Tailscale identity accepts only
  a job in that Environment.
- The agent calls `ollama/deepseek-v4.1-flash` at
  `https://bifrost.lab.orangecluster.nl/v1`. `AUDIT_API_KEY` holds the
  Bifrost virtual key `kmctl-ci`, which allows three Ollama models and no
  other provider. The key is not in Vault, so the operator copies it into
  the secret by hand.
- The agent's step unsets `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and
  `ACTIONS_ID_TOKEN_REQUEST_URL` before it starts, so the agent's process
  cannot ask GitHub for an OIDC token.

Rejected:

- **Keep the key in Vault.** The Vault role binds one branch, so the audit
  would have to run from `main` and check out the pull request's commit,
  which undoes running the pull request's own workflow and agent.
- **Stay on Ollama Cloud.** The operator routes its models through Bifrost.

## Consequences

- The audit job no longer holds no token: it may ask for an OIDC token, and
  `lab-auth` uses it to join the tailnet. It still holds no GitHub token,
  and the agent's process cannot ask for an OIDC token. Anyone who can push
  a branch here could already edit the workflow on it to join the tailnet,
  so this lets no one new in. A fork cannot start the audit.
- An audit run fails while the `kmctl-ci` key is missing from Bifrost or
  from `AUDIT_API_KEY`, and when the lab's edge is down.
- Another repository using the action still picks its own provider; this
  is this repository's workflow only.

## Corrections

- 2026-12-02: lab-auth now gets `vault-role: kmctl-knowledge-audit` and logs
  in to Vault to mint the MLflow token ([ADR 0082](0082-the-audit-job-logs-in-to-vault-to-mint-its-mlflow-token.md)),
  so "no `vault-role`" no longer holds. That role accepts this workflow on any
  ref, so the one-branch binding is no longer why the Bifrost key stays out of
  Vault.
- 2026-12-16: the lab replaced Bifrost with agentgateway. The agent now calls
  `https://agentgateway.lab.orangecluster.nl/v1`.
