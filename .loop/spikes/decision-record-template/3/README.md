---
type: spike
title: Spike decision-record-template/3
description: does a related front matter list on a decision pass strict OKF validation, kmctl check, kmaudit's tests and okf's MCP parser, and does okf's graph see it?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-04T08:09:24+00:00'
slug: decision-record-template
n: 3
outcome_written: true
---

# Spike decision-record-template/3

does a related front matter list on a decision pass strict OKF validation, kmctl check, kmaudit's tests and okf's MCP parser, and does okf's graph see it?

The command exited 0:

```
sh -c "set -e; python3 /tmp/claude-1000/s/902321181474/scratchpad/spike2/add_related.py && uv run python tests/vendor/okf/okf_validate.py .okf --strict && uv run kmctl check && uv run python /tmp/claude-1000/s/902321181474/scratchpad/spike2/okf_mcp_reads.py && uv run pytest packages/kmaudit -q"
```

## Outcome

The risk does not hold. With `related` added to ADR 0082 in a throwaway tree, strict OKF validation passed (103 concepts conformant), `kmctl check` passed, okf's MCP server parsed the record and returned the list in its front matter, and kmaudit's 302 tests passed. One cost it shows: okf's graph builds edges from body links and `sources` only, so get_neighbors and the visualize skill do not see `related` as edges, where a body link would have been one.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/add_related.py`: a copy of `/tmp/claude-1000/s/902321181474/scratchpad/spike2/add_related.py`, which the command used
- `files/okf_mcp_reads.py`: a copy of `/tmp/claude-1000/s/902321181474/scratchpad/spike2/okf_mcp_reads.py`, which the command used
