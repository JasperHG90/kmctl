---
type: plan
title: 'Plan: fix-renumbers-clash'
description: kmctl check --fix --base renumbers a branch's clashing decision record, and a how-to says how to keep duplicate numbers off main.
tags:
- plan
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T19:51:31+00:00'
slug: fix-renumbers-clash
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# fix-renumbers-clash

<!-- This template was registered in planning. To capture an idea as a stub
instead (intent for later, promoted by the operator), write the plan with
`status: draft` in its front matter before running loopctl ticket register.
A hand-written plan's front matter needs type: plan, title, description and
slug; loopctl ticket register fills in generated. Optional: epic, depends_on,
priority, status, strictness and blocking. -->

Relayed from: none
<!-- When this ticket carries a finding raised while building another ticket,
replace "none" with that ticket's slug and the finding, in one line (ADR 0001). -->

## Intent

When two branches add a decision record with the same number, `kmctl check
--base origin/main` fails and names the `kmctl mv` call that moves the
branch's record to the next free number, but leaves the move to the person.
After this ticket, `kmctl check --fix --base origin/main` (and the MCP
`check` tool with `fix` and `base`) runs that move itself, through the same
code as `kmctl mv`, and then checks; a clash it cannot attribute to one side
(both records new on the branch, or no `--base`) still only reports. A new
how-to page in `docs/how-to/` tells a team to turn on GitHub's "Require
branches to be up to date before merging", so a pull request whose number
clashes with a newer main must merge main, fail the check, and renumber
before it can merge. The outcome: in a test repository where main took the
branch's number, one `kmctl check --fix --base` leaves no clash and exit 0.

Code: `packages/kmctl/src/kmctl/checks.py` (`_check_decisions` works out the
move), `packages/kmctl/src/kmctl/mv.py` (`mv`),
`packages/kmctl/src/kmctl/__init__.py` (`check`),
`packages/kmctl/src/kmctl/mcp_server.py` (`check`). Everything that promises
`--fix` writes only the indexes changes with it: the `--fix` help, the MCP
tool's `fix` description and the server instructions, and
`docs/reference/commands.md` and `docs/reference/mcp-tools.md`.

## Problems

- P1: `kmctl check --fix --base` prints the renumber for a clashing decision number but does not run it, so whoever merges second renumbers by hand, again each time main moves.
- P2: Nothing tells a team that a pull request checked against an older main can merge a duplicate decision number, or which GitHub setting stops it.

## Goals

- G1: A clash with main's decision numbers is fixed by one command, locally or by an agent.
- G2: A duplicate decision number cannot reach main when the team turns on one GitHub setting.

## Outcomes

### O1: check --fix --base renumbers the branch's clashing decision record
- kind: behaviour
- goal: G1
- fixes: P1
- needs: none
- touches: `packages/kmctl/src/kmctl/checks.py`, `packages/kmctl/src/kmctl/__init__.py`, `packages/kmctl/src/kmctl/mcp_server.py`, `docs/reference/commands.md`, `docs/reference/mcp-tools.md`, `kmctl check`
- checked by: tests in `packages/kmctl/tests/test_check.py` that build a repository where the base took the branch's number, before and after merging the base, run `kmctl check --fix --base` and the MCP tool, and assert the record moved, its title and links follow, the check passes, and an unattributable clash is left alone
- seen by: operator

### O2: A how-to page says how to keep duplicate decision numbers off main
- kind: support
- goal: G2
- fixes: P2
- needs: O1
- touches: `new:docs/how-to/keep-decision-numbers-unique.md`
- checked by: `kmctl check` passes with the page, and the page names the GitHub setting, the CI check with `--base`, and the `kmctl check --fix --base origin/main` fix
- seen by: operator

## Could invalidate this plan

- R1: The move `_check_decisions` works out may not be one `kmctl mv` accepts and finishes, so running it leaves a clash or a broken link (for example after the merge, when two files in one tree share the number). Settled by spike:fix-renumbers-clash/1: before and after the merge, mv took the named move, rewrote the title, heading, index entry and link, and check --base passed. Its mentions list flags the other record's correct ADR lines, so --fix must not print mv's mentions as leftovers.
