---
type: spike
title: Spike audit-eval-langsmith/3
description: under langsmith 0.16.2 aevaluate(), do PydanticAI OTel spans from configure() + Agent.instrument_all() nest under the experiment row target run, go to the agent address, or nowhere, and which settings make them nest?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-29T19:12:42+00:00'
slug: audit-eval-langsmith
n: 3
outcome_written: true
---

# Spike audit-eval-langsmith/3

under langsmith 0.16.2 aevaluate(), do PydanticAI OTel spans from configure() + Agent.instrument_all() nest under the experiment row target run, go to the agent address, or nowhere, and which settings make them nest?

The command exited 0:

```
uv run --quiet --no-config --script /tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike-eval-r1/spike_eval_nesting.py
```

## Outcome

On the SDK side the risk does not hold, but only with one setting. Run offline against a fake LangSmith: one aevaluate() row, a FunctionModel agent with one tool call, 4 spans per run. With start_tracing as written (agent env, configure()), the spans go to the agent address (`Langsmith-Agent-Id: kmctl`) in a trace of their own, while aevaluate sends the row run to the experiment over REST. So today they land apart from the row. With no agent vars and configure(project_name=EXPERIMENT), they go to the experiment project but are still a separate trace.
Two settings put invoke_agent in the row run's trace (trace id = the row's run id) with its parent span id = the row run id's first 8 bytes, exported with `Langsmith-Project: EXPERIMENT` only. The first is configure(project_name=EXPERIMENT) plus running the agent inside `use_span(NonRecordingSpan(SpanContext(trace_id=run.trace_id, span_id=run.id[:8])))` built from `rh.get_current_run_tree()`, which is what run_helpers does in hybrid mode. The second is LANGSMITH_TRACING_MODE=hybrid, which also exports a stray AsyncTarget root span in a random trace with no example, so the context wrapper is the cleaner choice. Either way, configure() needs the experiment name before the run, so aevaluate(experiment=NAME) must get a fixed name.
Limit: the fake server cannot show how LangSmith joins the parent span id to the REST row run. The SDK's own `langsmith_run_id_from_otel_span_id` zero-pads span ids, which would not give the row's uuid7 id, so the join is unproven. The operator must check it live: one aevaluate row with the context wrapper, then confirm in the UI that invoke_agent sits under that row's AsyncTarget run.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/spike_eval_nesting.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/55c11e59-8512-407e-a916-04be246551c4/scratchpad/spike-eval-r1/spike_eval_nesting.py`, which the command used
