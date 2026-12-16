---
type: decision
title: "ADR 0065: The agent traces over plain OTLP to any collector"
description: "When OTEL_EXPORTER_OTLP_TRACES_ENDPOINT is set, the CI agent sends OpenTelemetry traces of each run, model request and tool call to that collector (MLflow, Phoenix, Langfuse, LangSmith), configured only by the standard OTEL_ variables; otherwise it sends nothing."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-29T19:53:15Z
status: stable
sources:
  - resource: "action/agent.py"
  - resource: ".github/workflows/knowledge-audit.yml"
verified:
  - by: human:jasper
    at: 2026-11-30T06:42:35Z
---

# ADR 0065: The agent traces over plain OTLP to any collector

## Context

[ADR 0063](0063-the-agent-traces-to-langsmith-over-otlp-when-asked.md) has
the agent trace to LangSmith through LangSmith's SDK
(`langsmith.integrations.otel.configure()`), addressed to a LangSmith agent.
The spans themselves were always standard OpenTelemetry: PydanticAI's
`Agent.instrument_all()` emits them with the GenAI conventions. Only the
set-up tied them to one vendor. The operator wants another collector,
starting with a self-hosted MLflow, and LangSmith's free tier caps traces.

## Decision

The agent sets up a plain OpenTelemetry tracer with an OTLP/HTTP exporter,
configured only by the standard `OTEL_*` variables, and sends nothing when
no endpoint is set.

- **On when an endpoint is set.** `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` (used
  as given) or `OTEL_EXPORTER_OTLP_ENDPOINT` (`/v1/traces` appended) turns it
  on. `OTEL_EXPORTER_OTLP_HEADERS` carries the collector's auth and routing
  headers, such as MLflow's `x-mlflow-experiment-id`. `OTEL_SERVICE_NAME` or
  `OTEL_RESOURCE_ATTRIBUTES` name the service, which defaults to
  `kmctl-audit`.
- **What is traced** is unchanged: the run, each model request and each tool
  call, with their content, flushed when the run ends.
- **No vendor code.** The script depends on `opentelemetry-sdk` and
  `opentelemetry-exporter-otlp-proto-http`, not `langsmith`. LangSmith still
  works as one collector: its OTLP URL, with its key and agent headers in
  `OTEL_EXPORTER_OTLP_HEADERS`.
- **CI.** Both workflows pass `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` from a
  repository variable and `OTEL_EXPORTER_OTLP_HEADERS` from a secret, since
  the headers can hold a key, to the audit step only.

Rejected:

- **A collector option per vendor.** Every collector here takes OTLP/HTTP,
  so a vendor switch would be code that the standard variables already make
  unnecessary.
- **Keep LangSmith's SDK beside a generic path.** Two set-ups to keep
  correct for the same spans.

## Consequences

- The old `LANGSMITH_*` variables no longer turn tracing on. A repository
  that traced to LangSmith sets the two `OTEL_*` values instead.
- ADR 0063 and ADR 0060 get a Correction that points here.

## Corrections

- 2026-12-02: this repository's workflow writes
  `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` and `OTEL_EXPORTER_OTLP_HEADERS` to
  `GITHUB_ENV` from a Vault-minted MLflow token ([ADR 0082](0082-the-audit-job-logs-in-to-vault-to-mint-its-mlflow-token.md)).
  Only the starter's workflow passes a repository variable and secret.
- 2026-12-16: the lab retired MLflow, so this repository's workflow sets no
  collector and its audit sends no traces. The agent still traces to any
  collector another repository names.
