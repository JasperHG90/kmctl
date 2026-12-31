---
type: verdict
title: 'Verdict: audit-tracing reviewer round 1'
description: 'reviewer verdict for round 1 of audit-tracing: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-11-29T08:26:05+00:00'
slug: audit-tracing
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The change does what the plan says. Tracing is opt-in, needs LANGSMITH_TRACING=true and a key, and goes to the agent address with no project. LANGSMITH_PROJECT is left out with a note. The provider shuts down in a finally that covers every return after start_tracing. Only the audit step gets the variables, and the key comes from a secret. I found no blocking defect. Three small fixes remain: the docs should say traces carry repository content (f1), the refusal note can blame the wrong variable (f2), and the starter test is weaker than its row (f3).

## Checked

- Gates: the briefing said not to rerun the whole stamp. Stamp 3ec89f51 (tree acd8694a, clean worktree) is green on lint, format, tests, integration and r1 to r8. I ran the r1 to r6 tests myself, plus the changed starter test test_pr_audit_on_writes_the_audit_workflow: 6 passed.
- Pinned vs test langsmith: the tests run under 0.14.17. I installed langsmith[otel]==0.16.2 in a scratch venv and checked configure() directly. It returns True for production and PRODUCTION, False for ci, and False for a project plus both agent variables. An empty LANGSMITH_ENDPOINT (an unset repository variable) falls back to api.smith.langchain.com. In both versions, the OTel exporter's header building (otlp_destination_headers sends Langsmith-Agent-Id and -Environment, never the project when an address is set) and configure() are the same code. So the tests' header assertions hold for the pinned version.
- r1: the test asserts the path /otel/v1/traces, both agent headers, no project header, the invoke_agent, chat and execute_tool spans, and the "left out" note while LANGSMITH_PROJECT=demo is set. It matches fails_when.
- r2: as a probe, I removed the finally from a scratch copy of the script and reran the tracing tests: all still pass. The SDK's TracerProvider registers an atexit shutdown, so spans flush at exit anyway. The row's behaviour (a timed-out run sends its spans) holds either way, and the test does fail if nothing arrives, so this is not a finding. See Notes.
- r3: the test checks that LANGSMITH_TRACING=false sends nothing, and that a refused environment sends nothing and says why. It does not assert directly that configure() is never called. But a configure() plus instrument_all() run against this receiver would send spans, so "nothing sent" stands in for it well enough.
- r4 to r7: these match the header, both workflows (vars for four settings, a secret for the key, the `|| 'production'` default, no project, previous and publish free of LANGSMITH) and the docs. r7's grep checks hold.
- Empty scope: that path returns before start_tracing. There is no agent call, so there is nothing to trace and no provider to shut down. Fine.
- Env mutation: setdefault and pop change only the script's own os.environ. The agent has no shell and starts no subprocess that would inherit them. refuse_tokens runs before this and checks GitHub tokens only.
- Workflow expressions: an unset vars.LANGSMITH_TRACING is empty, so tracing stays off. The secrets and vars syntax is right in both files, and the jinja raw blocks render.
- Consistency: ADR 0063 is a draft, the 0060 Correction links it, the index and log entries are present, and the docstring matches the behaviour. One gap is f1.

## Findings

- f1 (docs, non-blocking): pydantic-ai instrumentation includes message content by default, so traces hold the prompt, the files read and the replies. The opt-in limits the risk, but neither the how-to nor ADR 0063 says it. Fix: one sentence in each, saying repository content and prompts go to LangSmith when tracing is on. Alternatively, pass InstrumentationSettings(include_content=False) if the operator prefers.
- f2 (bug, non-blocking): reproduced with 0.16.2. LANGSMITH_AGENT_ID='my agent/x' makes configure() return False, and the agent's note then names the environment. Fix: word the note to cover both rules (id: lowercase letters, digits, hyphens; environment: one of the four values), or check which of the two is invalid.
- f3 (test-strength, non-blocking): add the ENDPOINT and AGENT_ID assertions, for example by comparing against the same five-entry mapping test_workflows.py uses.

## Notes

The finally around the agent call is harmless but not what flushes the spans. The SDK's atexit hook already does that on any normal exit, including sys.exit(1) after a timeout. The comment and plan rationale overstate it a little, but they are not false about the outcome, so I raise nothing. The finally would matter if run() were ever called in a long-lived process.
