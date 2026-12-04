---
description: "Check a choice against the decision bar before you or your agent write a decision record, and fix an accepted record without rewriting it."
stale_after: 2027-02-28
sources:
  - resource: "packages/kmctl/apm/claude/.apm/instructions/okf-bundle.instructions.md"
  - resource: "packages/kmctl/src/kmctl/scaffold.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
---

# Decide whether a choice needs a decision record

kmctl's rules and the `CLAUDE.md` block `kmctl init` writes hold your agent
to one bar, in these words:

> A decision record is written when a choice changes how the team builds software (process, architecture, conventions, the toolchain), even when a file in the change holds it, unless a check (a test or a lint that fails when someone breaks the choice) already enforces it. A product feature is not a decision by itself, and neither is a detail inside a choice already recorded: "we use prek" needs a record; "we add a pytest hook to prek" does not.

Use the same bar when you write a record yourself, or when you say yes or no
to a draft your agent wrote.

## Before you start

- The repository has an `.okf/` bundle (`kmctl init`).
- You have a choice in hand: one you are about to make, or one a draft
  decision on your branch records.

## Steps

1. Ask whether the choice changes how the team builds the software: how you
   work (review, release, branching), the architecture (packages, module
   boundaries, dependencies), a convention everyone follows, or the
   toolchain (build, test, CI, install). If it does not, stop: it needs no
   record.
2. Ask whether it is a product feature, or a detail of one: a new command,
   an option, a message, a default. If it is, stop. The feature's code,
   tests and `docs/` pages describe it.
3. Ask whether a check already enforces it: a test or a lint that fails
   when someone breaks the choice. If one does, stop: the check holds it.
   A file that only holds the choice, such as a config or a workflow, is
   not a check, so the choice still needs a record. A rule that is
   procedure belongs in a skill, and a code-level rule (such as "use arrow
   functions") in a lint.
4. Ask at what level the choice sits. A record covers the choice itself,
   not each detail inside it: "we use prek" needs a record; "we add a
   pytest hook to prek" does not, once the prek record exists. If the
   choice is a detail inside one already recorded, stop.
5. Otherwise ask your agent to write the record in the change that acts on
   the choice. It calls the `new` tool of kmctl's MCP server with kind
   `decision`, a title such as `Use a queue for jobs`, a one-sentence
   description and `draft` set. Then it fills its Context with Who this affects, Decision (with the alternatives you rejected
   and each requirement in a bold RFC 2119 key word), Consequences and
   Revisit when, and lists related records in `related`, in the template
   [Decision records](../reference/decision-records.md) gives. Accept it
   with `kmctl accept N` once you agree, or say yes in the agent's dialog.

When an accepted record goes stale later, leave its text as written:

- For a stale fact (a path, a count, a SHA), add a dated line under
  `## Corrections`, `- YYYY-MM-DD: <fact>.`, one line per stale fact,
  naming the fact and its new value. The section is the record's last; add
  it if the record has none.
- When the decision itself changed, have the agent write a superseding
  record with the `new` tool, then call the `supersede` tool with the old
  number, the new one and the reason.

## Check it worked

- `kmctl check` passes.
- On a branch, `kmctl check --base origin/main` prints no `rewrite` warning.
  A `rewrite` warning names an accepted record whose existing lines the
  branch changed; undo that edit and use one of the two fixes above.
