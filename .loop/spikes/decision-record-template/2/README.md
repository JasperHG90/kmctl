---
type: spike
title: Spike decision-record-template/2
description: does a related front matter list on a decision pass strict OKF validation, kmctl check, kmaudit's tests and okf's MCP parser, and does okf's graph see it?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-04T08:08:37+00:00'
slug: decision-record-template
n: 2
outcome_written: true
---

# Spike decision-record-template/2

does a related front matter list on a decision pass strict OKF validation, kmctl check, kmaudit's tests and okf's MCP parser, and does okf's graph see it?

The command exited 1:

```
sh -c "set -e; python3 /tmp/claude-1000/s/902321181474/scratchpad/spike2/add_related.py && uv run python tests/vendor/okf/okf_validate.py .okf --strict && uv run kmctl check && uv run python /tmp/claude-1000/s/902321181474/scratchpad/spike2/okf_mcp_reads.py && uv run pytest packages/kmaudit -q"
```

## Outcome

Setup failure, not an answer. The spike added `related` to ADR 0082: strict OKF validation passed (103 concepts conformant) and `kmctl check` passed. The okf MCP step then failed because apm_modules/ is not tracked, so the throwaway tree had no okf_mcp.py, and kmaudit tests never ran. Spike 3 reruns it with the main checkout copy of okf_mcp.py.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/add_related.py`: a copy of `/tmp/claude-1000/s/902321181474/scratchpad/spike2/add_related.py`, which the command used
- `files/okf_mcp_reads.py`: a copy of `/tmp/claude-1000/s/902321181474/scratchpad/spike2/okf_mcp_reads.py`, which the command used
