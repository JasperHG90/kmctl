---
type: spike
title: Spike superseded-records-stand-out/2
description: does a `## Superseded` section in .okf/decisions/index.md break strict OKF validation, kmctl check, okf_mcp's readers, or check --fix (and can section_index write that shape as a fixed point)?
tags:
- spike
generated:
  by: process:loopctl/3.1.0
  at: '2026-12-07T11:19:43+00:00'
slug: superseded-records-stand-out
n: 2
outcome_written: true
---

# Spike superseded-records-stand-out/2

does a `## Superseded` section in .okf/decisions/index.md break strict OKF validation, kmctl check, okf_mcp's readers, or check --fix (and can section_index write that shape as a fixed point)?

The command exited 0:

```
uv run python /tmp/claude-1000/s/278085935816/scratchpad/spike-sup-r2/r2_superseded_section.py
```

## Outcome

Exit 0: the risk does not hold. With .okf/decisions/index.md rewritten as 62 live entries, then `## Superseded`, then 25 deprecated ones, `okf_validate.py .okf --strict` reports it conformant, and `kmctl check` passes. `_check_index` only checks which entries are listed, not their order or headings, so a new entry appended after the section also passes.
Stock `check --fix` flattens it back to the old index byte for byte (section_index keeps only the lines above the first list item), so section_index has to change. A prototype (live entries, a blank line, `## Superseded`, the deprecated entries; it drops a trailing `## Superseded` from the kept header) turns the flat index into the sectioned one and gives the same bytes on a second run. It also moves an appended live entry above the heading, and keeps one heading when every record is superseded (a cosmetic extra blank line there).
okf_mcp at a8b96420: `read_concept('decisions/index')` returns the file verbatim, and its concept walk skips index.md (RESERVED). By reading the code, not running it: kmaudit skips index.md (SKIP_NAMES), kmctl's decisions tool and mv do not parse the section index, supersede.py writes it through section_index (so it gets the new shape for free), and scaffold only creates or union-merges it. No marker is needed.

## Files

- `run.json`: the command, when it ran, its exit, the commit and tree it ran on, and where its output went
- `stdout.txt`: its standard output
- `stderr.txt`: its standard error
- `files/r2_superseded_section.py`: a copy of `/tmp/claude-1000/s/278085935816/scratchpad/spike-sup-r2/r2_superseded_section.py`, which the command used
