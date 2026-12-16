---
type: decision
title: "ADR 0089: CI's model calls sign in to agentgateway with a one-hour token from Vault"
description: "The audit and release notes jobs each log in to Vault and mint a one-hour agentgateway token, so no model key is stored in GitHub."
tags: [decision]
generated:
  by: process:kmctl/1.2.0
  at: 2026-12-16T20:21:32Z
status: stable
sources:
  - resource: ".github/workflows/knowledge-audit.yml"
  - resource: ".github/workflows/release.yml"
related:
  - /decisions/0064-the-audit-job-reaches-bifrost-over-the-lab-tailnet.md
  - /decisions/0082-the-audit-job-logs-in-to-vault-to-mint-its-mlflow-token.md
  - /decisions/0085-only-the-release-notes-run-hermes-through-bifrost-on-the-lab-tailnet.md
verified:
  - by: human:JasperHG90
    at: 2026-12-16T20:23:17Z
---

# ADR 0089: CI's model calls sign in to agentgateway with a one-hour token from Vault

## Context

The knowledge audit and the release notes call a model through the lab's
gateway. The lab replaced that gateway, Bifrost, with agentgateway, which accepts
a short-lived Vault identity token. Until now both jobs used one virtual key that
never expired. The operator copied it into the `AUDIT_API_KEY` secret by hand
([ADR 0064](0064-the-audit-job-reaches-bifrost-over-the-lab-tailnet.md)).

The audit already logged in to Vault, but only for an MLflow token
([ADR 0082](0082-the-audit-job-logs-in-to-vault-to-mint-its-mlflow-token.md)).
The lab has retired MLflow. The release notes job was not allowed to log in at all
([ADR 0085](0085-only-the-release-notes-run-hermes-through-bifrost-on-the-lab-tailnet.md)).

### Who this affects

The operator, who sets up the lab's access and cuts releases, and anyone who can
push a branch here.

## Decision

Each job logs in to Vault through lab-auth with its own role and mints a one-hour
agentgateway token right before its model call. Nothing is stored in GitHub, so
nothing has to be copied or rotated. We rejected a new virtual key in
`AUDIT_API_KEY` because it would never expire. We rejected one role for both jobs
because the lab's Vault roles each accept one workflow file, and two names keep their calls
apart in the gateway's logs.

- The audit **MUST** log in as `kmctl-knowledge-audit` and the release notes job
  as `kmctl-release`.
- Each role **MUST** read only its own gateway token, and each token **MUST**
  reach only the model its workflow names. The lab's Terraform sets both.
- The token **MUST** be masked before anything else uses it.
- The Vault token **MUST NOT** reach the audit's agent or the Hermes action.

## Consequences

### What becomes easier

- No model key expires, leaks from a secret store or needs copying.
- The gateway's logs show the audit and the release notes as two callers.

### What becomes harder

- Vault must be up for a model call. When it is down the audit fails, and a
  release goes out with its draft notes.
- The audit's own spans go nowhere. The gateway still traces each model call, but
  not the agent's tool calls.

### Risks we accept

- Anyone who can push a branch can edit a workflow and mint a one-hour token for
  that one model.
- Steps after the login, such as Check the rewrite, can read the job's Vault
  token. It lasts five minutes and only mints the gateway token.
- GitHub's runner may put the OIDC variables back into a step that blanks them.
  A hijacked Hermes action could then log in as `kmctl-release` and mint the
  same one-model token.

## Revisit when

- The audit's own spans are needed again: they would need a collector and a login
  for it.
- The lab replaces agentgateway or Vault.

## Supersedes

- [ADR 0082](0082-the-audit-job-logs-in-to-vault-to-mint-its-mlflow-token.md): the lab retired MLflow, so the audit's Vault login mints a gateway token instead.
- The virtual key in `AUDIT_API_KEY` of [ADR 0064](0064-the-audit-job-reaches-bifrost-over-the-lab-tailnet.md): a minted token lasts an hour and needs no copying by hand.
- The ban on a Vault login in the release notes job of [ADR 0085](0085-only-the-release-notes-run-hermes-through-bifrost-on-the-lab-tailnet.md): the job needs that login to mint its own token.
