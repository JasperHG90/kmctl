---
type: verdict
title: 'Verdict: audit-tracing plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of audit-tracing: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-11-28T17:48:59+00:00'
slug: audit-tracing
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

The approach works. The spike shows that LangSmith's OTel setup plus
`Agent.instrument_all()` sends the agent run, model request and tool spans to
`LANGSMITH_ENDPOINT/otel/v1/traces`, and that they flush when the tracer
provider shuts down. One premise is wrong, though. The plan passes a project
name and the agent address variables together. LangSmith treats those as
competing destinations: as written, the explicit project silently overrides
the `LANGSMITH_AGENT_ID=kmctl` and `LANGSMITH_AGENT_ENVIRONMENT` the operator
asked for. Done the other way round, the combination turns tracing off
without an error. The plan has to choose a destination before building.

## Checked

- Spike audit-tracing/1: README outcome, stdout (the receiver got
  `invoke_agent agent`, `chat test` x2, `execute_tool read_file` on
  `/otel/v1/traces`), run.json (exit 0) and the script. Risk 1 is settled for
  export and flush. The script set the AGENT vars and passed project_name,
  but it never inspected where the spans would land.
- langsmith source, 0.14.17 (`.venv`) and 0.16.2 (uv cache):
  `integrations/otel/__init__.py` configure, `processor.py` OtelExporter,
  `address.py` `_resolve`/`address_from_env`, `utils.get_env_var`. Empty env
  values count as unset, so `${{ vars.X }}` expanding to `''` is harmless,
  and an unset `LANGSMITH_ENDPOINT` falls back to the default. configure
  returns False with only a warning when there is no key or when it raises.
- PR #83's `action/agent.py`: `run` returns 1 from the `except` branches
  around `asyncio.run(run_agent(...))`, and `run_agent` wraps `agent.run` in
  `asyncio.wait_for`. Shutting the provider down in a `finally` around that
  call covers the timeout and failure paths. r2 covers the timeout.
- Key exposure: `Workspace.resolve` resolves symlinks, then refuses any path
  outside `roots=[repo]`, so `/proc/self/environ` cannot be read, even
  through a symlink in the pull request. The LangSmith key is exposed the
  same way `AUDIT_API_KEY` already is. `refuse_tokens` guards GitHub tokens,
  and nothing calls for scrubbing the LangSmith key.
- Workflow: the audit job's "Run the agent" step already holds
  `AUDIT_API_KEY` from secrets. `vars.LANGSMITH_AGENT_ENVIRONMENT || 'ci'`
  is valid there. The starter's audit step is a `uses:` step, and a
  composite action's run steps inherit that step's env, so consumers need
  no action input.
- Facts against prose: O1 to O3 match the intent. `needs` and `kind` are
  sound. ADR 0063 follows the 0062 that audit-comment-per-run plans. ADR
  0060 has Corrections, which r7's awk reads.

## Findings

- p1: the plan assumes `project_name` and the `LANGSMITH_AGENT_*` variables
  work together, but they are rival destinations. The project wins silently,
  or tracing turns off silently. Choose one destination and test it.

## Notes

- The `previous` and `publish` jobs also run `agent.py` with
  `uv run --script`, so they will install the new dependencies too. That
  costs time but is harmless as long as the import stays inside `run`.
- `uv add --script` writes a lower bound, while pydantic-ai is pinned
  exactly. The project-or-address behaviour is recent, so consider pinning
  langsmith.
- The intent says a repository using the action "sets the same variables in
  the step's env", while O2 edits the starter template. r6 covers it. It
  would help if the prose said the starter passes them from vars and secrets.
