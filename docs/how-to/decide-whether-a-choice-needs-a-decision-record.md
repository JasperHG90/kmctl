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

> A decision record is written only when a choice changes how the team builds software (process, architecture, conventions, the toolchain) and no code or lint already enforces it. A product feature, or a detail of one, is not a decision by itself.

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
3. Ask whether code or a lint already enforces it. If a check fails when
   someone breaks the choice, stop: the check holds it. A rule that is
   procedure belongs in a skill, and a code-level rule (such as "use arrow
   functions") in a lint.
4. Otherwise ask your agent to write the record in the change that acts on
   the choice. It calls the `new` tool of kmctl's MCP server with kind
   `decision`, a title such as `Use a queue for jobs`, a one-sentence
   description and `draft` set. Then it fills its Context, Decision (with the alternative you rejected) and
   Consequences in the short shape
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
