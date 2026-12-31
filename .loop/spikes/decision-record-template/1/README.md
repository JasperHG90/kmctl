---
type: spike
title: Spike decision-record-template/1
description: do existing accepted decision records still pass kmctl check and strict OKF validation once the decision kind lists a Revisit when section?
tags:
- spike
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-04T07:21:51+00:00'
slug: decision-record-template
n: 1
outcome_written: true
---

# Spike decision-record-template/1

do existing accepted decision records still pass kmctl check and strict OKF validation once the decision kind lists a Revisit when section?

The command exited 0:

```
sed -i 's/sections=\["Context", "Decision", "Consequences"\]/sections=["Context", "Decision", "Consequences", "Revisit when"]/' packages/kmctl/src/kmctl/kinds.py && grep -q 'Revisit when' packages/kmctl/src/kmctl/kinds.py && uv run kmctl check && uv run python tests/vendor/okf/okf_validate.py .okf --strict
```

## Outcome

The risk does not hold. With "Revisit when" added to the decision kind sections in the throwaway tree, `kmctl check` reported all checks passed and strict OKF validation found the 103 concepts conformant: nothing holds an existing record to the section list. Only accept.unfilled reads the list, and only for sections a record has.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
