---
type: spike
title: Spike apm-039-compat/14
description: 'in user scope, does okf-skills without skills: install after apm approve -g as a native Claude Code plugin that claude plugin list shows enabled, from a repo and from a git worktree?'
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T09:53:25+00:00'
slug: apm-039-compat
n: 14
outcome_written: true
---

# Spike apm-039-compat/14

in user scope, does okf-skills without skills: install after apm approve -g as a native Claude Code plugin that claude plugin list shows enabled, from a repo and from a git worktree?

The command exited 1:

```
uv run python /tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2n/probe.py
```

## Outcome

APM side works; Claude Code side is unproven. Fresh user scope, APM 0.39.3, okf-skills in plain shorthand: install 1 exits 0 but **parks** okf ("a transitive plugin with MCP servers needs a pinned approval"; `--trust-transitive-mcp` is the one-run escape). `apm approve -g scaccogatto/okf-skills` (exit 0) pins hook, MCP and plugin hashes in `~/.apm/apm.yml` and warns it "turns on the executable gate": install 2 (exit 0) then deploys okf natively but parks kmctl's SessionStart hook and both MCP servers until `apm approve -g <pkg>` and `apm approve -g local:<pkg>/claude`. After that, install 3 exits 0.
End state: okf plugin at `~/.agents/plugins/okf/` (4 skills, Stop hook `hooks/hooks.json`, MCP `bundle` in `.mcp.json`). `<cfg>/settings.json` has `extraKnownMarketplaces.apm-u-577cb5b3` = `{source: directory, path: <ABSOLUTE>/home/.agents/plugins}` and `enabledPlugins {"okf@apm-u-577cb5b3": true}`. kmctl: 8 loose skills, hook `sh "$HOME/.claude/hooks/claude/kmctl-briefing.sh"`, MCP `bundle` and `kmctl` in `<cfg>/.claude.json`. `claude plugin validate` passes both marketplace and plugin.
But `claude plugin list --json` and `claude plugin marketplace list --json` (Claude Code 2.1.334) show no okf and no marketplace from either the scratch repo or its `git worktree` (spike 13 has the full listings: builtins only, marketplaces `[]`). The non-interactive CLI does not register `extraKnownMarketplaces`; that seems to happen only at interactive start, which this spike did not run. APM itself warns native plugins "are reported not to load in git worktrees, in non-interactive claude -p runs".
So: does not settle the risk. It shows the install path needs three approvals, not one, and that no non-interactive command confirms Claude loads okf, in a worktree or not. Real /home/vscode/.claude/settings.json unchanged (0 kmctl lines before and after).

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/probe.py`: a copy of `/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/spike-r2n/probe.py`, which the command used
