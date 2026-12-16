---
type: decision
title: "ADR 0082: The audit job logs in to Vault to mint its MLflow token"
description: "Superseded by ADR 0089. The audit job logs in to Vault through lab-auth only to mint a one-hour MLflow token, replacing the OTLP headers secret."
tags: [decision]
generated:
  by: process:kmctl/1.0.0
  at: 2026-12-02T11:05:51Z
status: deprecated
sources:
  - resource: ".github/workflows/knowledge-audit.yml"
verified:
  - by: human:JasperHG90
    at: 2026-12-02T19:14:35Z
---

# ADR 0082: The audit job logs in to Vault to mint its MLflow token

> Superseded by [ADR 0089](0089-ci-s-model-calls-sign-in-to-agentgateway-with-a-one-hour-token-from-vault.md) on 2026-12-16.

## Context

The agent traces over OTLP ([ADR 0065](0065-the-agent-traces-over-plain-otlp-to-any-collector.md)),
and the operator's MLflow takes a session, an access token or a Vault identity
token. An access token in the `OTEL_EXPORTER_OTLP_HEADERS` secret expires
within a year and is rotated by hand. The audit job had no Vault login
([ADR 0064](0064-the-audit-job-reaches-bifrost-over-the-lab-tailnet.md)).

## Decision

We chose to pass lab-auth `vault-role: kmctl-knowledge-audit` and mint a
one-hour MLflow token each run over a stored access token, because nothing
then expires or needs rotating. localstack's role accepts this workflow file
on any ref and reads only that token's path (localstack ADR 0040).

## Consequences

- A step after lab-auth mints the token, finds or creates `kmctl-audit`, and
  writes the endpoint and `OTEL_EXPORTER_OTLP_HEADERS` to `GITHUB_ENV`. The
  endpoint is in the workflow, not a repository variable. The agent step
  names no `OTEL_` variable and unsets `VAULT_TOKEN`.
- The step may fail without failing the audit, which then runs untraced.
- Anyone who can push here can get a one-hour token that writes the
  experiments kmctl-ci creates.
