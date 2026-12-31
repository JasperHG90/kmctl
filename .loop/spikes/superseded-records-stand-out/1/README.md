---
type: spike
title: Spike superseded-records-stand-out/1
description: does a "Superseded by" line under the title and a description prefix on an accepted decision trip kmctl check (rewrite, length, unfilled), strict OKF validation, kmaudit's section reader or CI's skip?
tags:
- spike
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T11:19:10+00:00'
slug: superseded-records-stand-out
n: 1
outcome_written: true
---

# Spike superseded-records-stand-out/1

does a "Superseded by" line under the title and a description prefix on an accepted decision trip kmctl check (rewrite, length, unfilled), strict OKF validation, kmaudit's section reader or CI's skip?

The command exited 0:

```
uv run python /tmp/claude-1000/s/278085935816/scratchpad/spike-sup-r1/sup_r1.py
```

## Outcome

On a clone of 696f58ef, a `> Superseded by [ADR 0067](...) on 2026-12-07.` line under the `#` title plus a "Superseded by ADR 0067. " description prefix, on ADR 0023 and 0059 (status: deprecated) and on ADR 0001 (status: stable, as a control), committed on a branch: `kmctl check --base <fork>`, `kmctl check` and strict `okf_validate.py .okf --strict` all exit 0 with no new output line (no rewrite, decision-length or decision-unfilled finding). kmaudit's `concept_sections` reads all three without error (0 sections for the deprecated two, which it skips; 11 for 0001). The only CI skip today, `scripts/release.py check-range`, exits 1 ("raises no package's version"), so such a commit gets full CI; no accept-only skip exists in scripts/, .github/ or action/ to misjudge it. Settles R1: no check treats the top line and description change as a rewrite. Limit: check_rewrites compares only body lines of `status: stable` records, and inserted lines and front matter are outside it by design (checks.py docstring), so this holds as long as that rule stays.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/sup_r1.py`: a copy of `/tmp/claude-1000/s/278085935816/scratchpad/spike-sup-r1/sup_r1.py`, which the command used
