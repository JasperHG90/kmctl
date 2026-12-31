---
type: plan
title: 'Plan: audit-tracing'
description: The reread agent sends OpenTelemetry traces to LangSmith when the LANGSMITH_ environment asks for it, in CI and locally, and stays silent otherwise.
slug: audit-tracing
schema_version: '2.0'
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T17:44:29+00:00'
---

# audit-tracing

Relayed from: none

## Intent

The operator, 2026-11-28, wants the agent traced over OTLP to LangSmith,
with the environment LangSmith documents: `LANGSMITH_TRACING=true`,
`LANGSMITH_ENDPOINT` (EU: `https://eu.api.smith.langchain.com`),
`LANGSMITH_API_KEY`, `LANGSMITH_AGENT_ID=kmctl`,
`LANGSMITH_AGENT_ENVIRONMENT`, and settable in CI with the API key as a
secret. ADR 0060 removed the earlier Langfuse tracing as not serving the
pull request check; this brings tracing back, to LangSmith only.

- **One destination: the agent address.** In LangSmith a project and an
  agent address compete: an explicit `project_name` wins and silently drops
  `LANGSMITH_AGENT_ID` and `LANGSMITH_AGENT_ENVIRONMENT`, and with
  `LANGSMITH_PROJECT` and both agent variables set, `configure` logs a
  warning, returns False and traces nothing. The operator's environment
  names an agent (`kmctl`, environment `local` or `ci`), so traces go to
  that address: `run` calls `configure()` without `project_name`, and when
  `LANGSMITH_PROJECT` is set beside the agent variables it says so on
  stderr and leaves it out, rather than tracing nothing.
- **The script.** `action/agent.py` declares `langsmith[otel]==0.16.2`,
  pinned like pydantic-ai since the address behaviour is recent, and
  `opentelemetry-exporter-otlp` in its inline header (`uv add --script`,
  since the script carries its own dependencies). When
  `LANGSMITH_TRACING` is `true` and `LANGSMITH_API_KEY` is set, `run`
  imports langsmith inside the function, calls `configure()` and
  `Agent.instrument_all()`, so each run, model request and tool call is
  traced to the agent address, and shuts the tracer provider down in a
  `finally` around the agent call, so the spans flush also when the run
  fails or times out. Otherwise it does neither and sends nothing.
- **CI.** This repository's audit job and the starter's audit step pass
  `LANGSMITH_TRACING`, `LANGSMITH_ENDPOINT`, `LANGSMITH_AGENT_ID` and
  `LANGSMITH_AGENT_ENVIRONMENT` from repository variables and
  `LANGSMITH_API_KEY` from a secret, with `LANGSMITH_AGENT_ENVIRONMENT`
  defaulting to `production`: LangSmith takes only `local`, `development`,
  `staging` or `production` and refuses anything else (found while
  building: `ci` made `configure` return False), and the agent names those
  values on stderr when LangSmith refuses; no `LANGSMITH_PROJECT`. The audit job still holds no GitHub token; the agent
  has no shell, so it cannot read the LangSmith key either. A repository
  using the action sets the same variables in the step's `env`.
- **Records.** A draft ADR records tracing to LangSmith, and ADR 0060 gets a
  Correction.

It worked when a run with the LangSmith environment set sends spans for the
agent run, its model requests and tool calls to `LANGSMITH_ENDPOINT`, a run
without it sends nothing, and the workflow passes the variables and the
secret to the audit step.

## Problems

- P1: The agent's runs leave no trace of what the model asked and the tools returned, so a wrong or slow audit cannot be inspected after the fact.

## Goals

- G1: Every audit run, locally or in CI, can be inspected in LangSmith when the operator turns tracing on.

## Outcomes

### O1: The agent traces to LangSmith when the environment asks
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: tests that with `LANGSMITH_TRACING=true`, a key and the agent variables the run posts OTLP spans for the agent run, a model request and a tool call to a local receiver set as `LANGSMITH_ENDPOINT`, addressed to the agent (the export carries the agent id and environment, not a project), also when the run times out; that `LANGSMITH_PROJECT` beside the agent variables is left out with a note and tracing still happens; that without the variables nothing is sent; and that the script header lists `langsmith[otel]==0.16.2` and `opentelemetry-exporter-otlp`
- seen by: operator

### O2: CI passes the LangSmith environment to the audit step
- kind: behaviour
- goal: G1
- fixes: P1
- needs: O1
- touches: `.github/workflows/knowledge-audit.yml`, `tests/scripts/test_workflows.py`, `starter/.github/workflows/{% if pr_audit %}knowledge-audit.yml{% endif %}.jinja`, `packages/kmctl/tests/test_starter.py`
- checked by: workflow tests that the audit step's env takes `LANGSMITH_API_KEY` from a secret, `LANGSMITH_TRACING`, `LANGSMITH_ENDPOINT` and `LANGSMITH_AGENT_ID` from repository variables and `LANGSMITH_AGENT_ENVIRONMENT` from one defaulting to `production`, sets no `LANGSMITH_PROJECT`, and that no other job gets them
- seen by: operator

### O3: The docs and records follow
- kind: support
- goal: G1
- fixes: P1
- needs: O1, O2
- touches: `docs/how-to/install-the-plugin-and-the-ci-action.md`, `new:.okf/decisions/0063-the-agent-traces-to-langsmith-over-otlp-when-asked.md`, `.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md`
- checked by: an eval row that the how-to names each LANGSMITH_ variable and the secret, ADR 0063 is a draft and ADR 0060's last Correction links it
- seen by: operator

## Could invalidate this plan

- 1. Export: LangSmith's OTel setup might not send to `LANGSMITH_ENDPOINT`, or the spans might not flush before the script exits, so CI runs would leave no trace. Where they land (project or agent address) is settled in the prose: the agent address, with no project. spike:audit-tracing/1 settled it: an offline run sent `invoke_agent`, `chat` and `execute_tool` spans to `LANGSMITH_ENDPOINT/otel/v1/traces` on a local receiver, flushed by shutting the tracer provider down before exit.
