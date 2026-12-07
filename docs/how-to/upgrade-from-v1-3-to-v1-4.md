---
description: "Move a repository on kmctl v1.3 to v1.4: upgrade, run kmctl check --fix once, and commit its rewrite of the decisions index and superseded records on its own."
stale_after: 2027-03-07
sources:
  - packages/kmctl/src/kmctl/supersede.py
  - packages/kmctl/src/kmctl/checks.py
  - packages/kmctl/src/kmctl/accept.py
  - packages/kmctl/src/kmctl/review_due.py
---

# Upgrade from v1.3 to v1.4

v1.4 makes a superseded decision record say so where a reader starts, and
keeps the `new` tool's writing tips out of written records. The first
`kmctl check --fix` after the upgrade rewrites your decisions index and
your superseded records once. This page has you make that rewrite its own
commit, so it does not land inside unrelated work.

What changes for you:

- **Superseded records are marked at the top.** A deprecated record that
  names its replacement gets a `> Superseded by [ADR N](...)` line under
  its title, and its `description` starts with "Superseded by ADR N.", so a
  search result shows it. The old line at its end stays.
- **The decisions index has a `## Superseded` section.** Deprecated
  records move below the live ones in `.okf/decisions/index.md`.
- **Accepting removes HTML comments.** `kmctl accept`, the MCP `accept`
  tool and the CI action's Commit suggestion remove every HTML comment
  outside code from the record, such as the writing tips `new` leaves.
  `kmctl check` fails a record a change adds that is not a draft and still
  holds one (check `decision-comment`).
- **Review due skips deprecated records.** The `review_due` tool no longer
  lists a concept whose status is `deprecated`.

Plain `kmctl check`, and the kmctl CI action that runs it, still pass an
index in the old order and records without the new lines. A hook that runs
`kmctl check --fix` does not: a project made from the starter runs one in
prek, locally and in CI (`prek run --all-files`), and it fails until the
rewrite is committed.

## Before you start

- The repository runs kmctl v1.3: `apm.yml` pins kmctl's package with
  `ref: v1.3.0` (or another v1.3 tag).
- Your working tree is clean, so the rewrite is the only change in its
  commit.

## Steps

1. Upgrade as usual: set kmctl's `ref` in `apm.yml` to `v1.4.0`, run
   `apm install`, then `kmctl init`. A project made from the starter runs
   `just upgrade v1.4.0` instead.
2. Before any other change, run:

   ```sh
   kmctl check --fix
   ```

   It adds the top line and the description prefix to each deprecated
   record that names its replacement, and writes `.okf/decisions/index.md`
   with the `## Superseded` section. A deprecated record that names no
   replacement only moves in the index.
3. Read the diff. Each superseded record gains one line under its title and
   a longer `description`; no existing line of its body changes, so
   `kmctl check --base origin/main` reports no rewrite.
4. Commit the rewrite on its own, for example as
   `chore: mark superseded decision records (kmctl v1.4)`, together with the
   upgrade from step 1.

If a pre-commit hook runs `kmctl check --fix`, as the starter's does,
skipping step 2 makes your next commit stop: the hook rewrites the files,
prek fails because they changed, and you stage the rewrite and commit again,
now mixed with that work. kmctl's published hook runs plain `kmctl check`,
which changes nothing.

## Check it worked

- `kmctl check` passes.
- `.okf/decisions/index.md` has a `## Superseded` heading, with every
  deprecated record below it.
- A superseded record, such as one `kmctl supersede` marked earlier, opens
  with `> Superseded by [ADR N](...)` under its title.
- A second `kmctl check --fix` changes nothing.
