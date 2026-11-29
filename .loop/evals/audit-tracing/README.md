---
type: eval
title: 'Eval: audit-tracing'
description: 'Definition of done for audit-tracing: 8 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-29T08:04:26+00:00'
slug: audit-tracing
signoff:
  signer: delegated:jasperginn@gmail.com/claude
  hash: 37dbd382a046815e253bbb39c6223e553e932f0e6328fbe53f5eca0814eecc7b
  at: '2026-11-29T08:04:26+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: with LANGSMITH_TRACING=true, a key and the agent variables, run posts OTLP spans for the agent run, a model request and a tool call to a local receiver set as LANGSMITH_ENDPOINT, addressed to the agent id and environment, not a project; LANGSMITH_PROJECT beside them is left out with a note
  Fails when: no spans arrive, one of the three is missing, the export names a project, or a set LANGSMITH_PROJECT stops tracing
- r2: spans are flushed when the run times out
  Fails when: a timed-out run sends nothing
- r3: without the LANGSMITH_ environment nothing is sent and no tracer is configured
  Fails when: a span is sent or configure is called
- r4: the script header lists langsmith[otel]==0.16.2 and opentelemetry-exporter-otlp
  Fails when: either is missing
- r5: the audit step's env takes LANGSMITH_API_KEY from a secret, LANGSMITH_TRACING, LANGSMITH_ENDPOINT and LANGSMITH_AGENT_ID from repository variables, LANGSMITH_AGENT_ENVIRONMENT from one defaulting to production, no LANGSMITH_PROJECT, and no other job gets them
  Fails when: a value comes from the wrong place, the default is missing, or another job gets them
- r6: the starter's audit step passes the same LANGSMITH_ environment
  Fails when: the rendered workflow lacks it
- r7: the how-to names each LANGSMITH_ variable and the secret; ADR 0063 is a draft and ADR 0060's last Correction links it
  Fails when: a page or record lacks it
- r8: the repository's hooks pass on every file
  Fails when: prek run --all-files exits nonzero
