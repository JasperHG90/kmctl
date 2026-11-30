---
type: spike
title: Spike kmctl-mcp-server/1
description: does agy 1.5.20 start a uvx git+ MCP server from a project's .agents/mcp_config.json and offer its tools to the agent?
tags:
- spike
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-30T17:37:09+00:00'
slug: kmctl-mcp-server
n: 1
outcome_written: true
---

# Spike kmctl-mcp-server/1

does agy 1.5.20 start a uvx git+ MCP server from a project's .agents/mcp_config.json and offer its tools to the agent?

The command exited 0:

```
/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/agy_mcp_spike.sh
```

## Outcome

## Outcome

agy 1.5.20, run headless from a scratch project whose `.agents/mcp_config.json`
declares kmaudit's server as
`uvx --from git+https://github.com/JasperHG90/kmctl@kmaudit-v0.1.0#subdirectory=packages/kmaudit kmaudit mcp`,
started that server and offered all 11 of its tools to the agent (namespaces,
claims_todo, claims_submit, claims_list, checks_todo, checks_try,
checks_submit, checks_run, checks_list, coverage, judge), listed without
calling any tool. The operator's interactive run the same day called
`namespaces` and got `{"namespaces": []}`. So a uvx git+ server with a
`#subdirectory` fragment, launched from the project config, works in agy;
`kmctl mcp` installed the same way will too.

## Settles risk 2

yes

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/agy_mcp_spike.sh`: a copy of `/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/agy_mcp_spike.sh`, which the command used
