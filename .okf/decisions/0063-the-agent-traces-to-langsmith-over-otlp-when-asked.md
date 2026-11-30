---
type: decision
title: "ADR 0063: The agent traces to LangSmith over OTLP when asked"
description: "When LANGSMITH_TRACING is true and a key is set, the CI agent sends OpenTelemetry traces of each run, model request and tool call to the LangSmith agent address its environment names; otherwise it sends nothing."
tags: [decision]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-29T08:17:31Z
status: stable
sources:
  - resource: "action/agent.py"
  - resource: ".github/workflows/knowledge-audit.yml"
verified:
  - by: human:jasper
    at: 2026-11-29T10:15:20Z
  - by: human:jasper
    at: 2026-11-30T06:42:35Z
---

# ADR 0063: The agent traces to LangSmith over OTLP when asked

## Context

[ADR 0060](0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md)
removed the agent's Langfuse tracing as not serving the pull request check.
Without traces, a wrong or slow audit cannot be inspected after the fact:
what the model asked, which files it read, what it was sent back for. The
operator wants runs traced to LangSmith, locally and in CI.

## Decision

The agent sends OpenTelemetry traces to LangSmith when `LANGSMITH_TRACING`
is `true` and `LANGSMITH_API_KEY` is set, and sends nothing otherwise.

- **Agent address, not a project.** The traces go to the LangSmith agent
  that `LANGSMITH_AGENT_ID` (default `kmctl`) and
  `LANGSMITH_AGENT_ENVIRONMENT` (default `local`; in CI `production`)
  name, at `LANGSMITH_ENDPOINT`. LangSmith treats a project and an agent
  address as competing destinations and traces nothing when given both, so
  a `LANGSMITH_PROJECT` beside them is left out with a note. LangSmith
  accepts only `local`, `development`, `staging` and `production` as the
  environment; the agent says so when it refuses one.
- **What is traced.** The agent run, each model request and each tool call
  (`Agent.instrument_all()` after `langsmith.integrations.otel.configure()`),
  flushed when the run ends, also after a failure or a timeout. A trace
  holds their content: the prompt, every file the agent read and the
  model's replies, which is why tracing stays off until a repository turns
  it on.
- **CI.** The audit job takes the key from the `LANGSMITH_API_KEY` secret and
  the other settings from repository variables. The audit job still holds
  no GitHub token, and the agent has no shell, so it cannot read the key.
- **Dependencies.** `langsmith[otel]`, pinned, and
  `opentelemetry-exporter-otlp` in the script's inline header.

Rejected:

- **A LangSmith project per repository.** It drops the agent id and
  environment the operator set, and with both set LangSmith traces nothing.
- **Bring back Langfuse.** The operator traces to LangSmith.

## Consequences

- Turning tracing on is a repository setting: one secret and a few
  variables. A repository using the action sets the same in the step's env.
- ADR 0060 gets a Correction that points here.

## Correction, 2026-11-29, plain OTLP

The agent no longer traces through LangSmith's SDK or reads the
`LANGSMITH_*` variables.
[ADR 0065](0065-the-agent-traces-over-plain-otlp-to-any-collector.md) has it
send the same spans over plain OTLP/HTTP to any collector that
`OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` names, with `OTEL_EXPORTER_OTLP_HEADERS`
for its headers; LangSmith is one such collector.
