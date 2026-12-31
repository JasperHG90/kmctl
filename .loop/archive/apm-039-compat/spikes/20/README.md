---
type: spike
title: Spike apm-039-compat/20
description: Can APM 0.39.3 install okf's two agents (agents/bundle-weaver.md, agents/event-analyzer.md) at the pinned commit as a single-file or folder dependency? Exits 0 when APM refuses both forms, which shows no pinned dependency can bring them.
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T10:12:34+00:00'
slug: apm-039-compat
n: 20
outcome_written: true
---

# Spike apm-039-compat/20

Can APM 0.39.3 install okf's two agents (agents/bundle-weaver.md, agents/event-analyzer.md) at the pinned commit as a single-file or folder dependency? Exits 0 when APM refuses both forms, which shows no pinned dependency can bring them.

The command exited 0:

```
sh -c B=/tmp/claude-1000/-home-vscode-workspace/463f518f-f8fe-4418-81fd-1b5863219ed2/scratchpad/okfagents3; C=a8b96420de90d102c43cda1693d01ec4f925f2ab; refused=0; for form in agents/bundle-weaver.md agents; do d=$B/$(echo $form | tr / _); mkdir -p $d && cd $d && git init -q && printf "name: p\nversion: 0.0.1\ntargets: [claude]\ndependencies:\n  apm:\n    - scaccogatto/okf-skills/%s#%s\n" $form $C > apm.yml; if apm install --target claude; then echo "ACCEPTED $form"; else echo "REFUSED $form"; refused=$((refused+1)); fi; done; test $refused -eq 2
```

## Outcome

APM 0.39.3 refused both forms for okf's agents at the pinned commit. As a single file (scaccogatto/okf-skills/agents/bundle-weaver.md): "Individual files must end with one of: .prompt.md, .instructions.md, .agent.md". As the agents/ folder: "Not a valid APM package: no apm.yml, SKILL.md, hooks, or plugin structure found". So no pinned dependency can bring bundle-weaver and event-analyzer until okf renames them *.agent.md; kmctl ships pinned copies meanwhile (operator choice).

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
