---
type: spike
title: Spike audit-tracing/1
description: do LangSmith OTel setup and PydanticAI instrumentation send a run spans to LANGSMITH_ENDPOINT and flush before exit?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-28T17:46:44+00:00'
slug: audit-tracing
n: 1
outcome_written: true
---

# Spike audit-tracing/1

do LangSmith OTel setup and PydanticAI instrumentation send a run spans to LANGSMITH_ENDPOINT and flush before exit?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_trace.sh
```

## Outcome

The risk does not hold. With the pinned pydantic-ai-slim 2.57.0, langsmith 0.16.2 [otel] and opentelemetry-exporter-otlp, configure(project_name=...) plus Agent.instrument_all() sent an offline test-model run with one tool to LANGSMITH_ENDPOINT + /otel/v1/traces on a local receiver: spans "invoke_agent agent", two "chat test" and "execute_tool read_file", flushed by shutting the tracer provider down before exit.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_trace.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike_trace.sh`, which the command used
