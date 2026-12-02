---
description: "kmctl v2.1.0 drops handoffs: move what is worth keeping from .okf/handoffs/ into a practice or proposal, delete the folder, then upgrade as usual."
stale_after: 2027-03-02
sources:
  - packages/kmctl/src/kmctl/mcp_server.py
  - packages/kmctl/src/kmctl/briefing.py
  - packages/kmctl/src/kmctl/kinds.py
---

# Upgrade from v2.0 to v2.1

Handoffs are gone in kmctl v2.1.0. v2.0 had already dropped the `handoff`
and `continue` skills; v2.1 removes the rest:

- kmctl's MCP server has no `handoffs` tool.
- The `new` tool has no `handoff` kind and no `key` argument. A call with
  `kind: handoff` is refused and names the kinds it takes: `decision`,
  `practice`, `proposal`, `prototype` and `doc`.
- The `schema` tool no longer lists a `handoff` kind.
- `kmctl briefing` no longer counts live handoffs or names the newest, and
  `kmctl briefing --json` has no `state` key.
- The `review_due` tool returns no `expired_handoffs` list.
- The `new` tool's result has no `updated` key; it was only true when a
  handoff was updated in place.
- The rules kmctl's package installs, the `write-docs` skill and the block
  `kmctl init` writes no longer mention `.okf/handoffs/`.

## Before you start

- You run kmctl v2.0, installed with APM 0.39.3. If your `apm.lock.yaml`
  says `apm_version: 0.33.0`, follow
  [Upgrade from v1.0 to v2.0](upgrade-from-v1-0-to-v2-0.md) first.
- The working tree is clean, so you can review what the upgrade changes.

## Steps

### 1. Keep what matters from `.okf/handoffs/`, then delete it

Skip this step if your repository has no `.okf/handoffs/` folder.

Read each page in `.okf/handoffs/`. Most describe work that is done or
dropped and need nothing. When one holds something still worth knowing,
ask your agent to write it up with kmctl's `new` tool: a lesson as a
practice (`kind: practice`), a design not yet built as a proposal
(`kind: proposal`). The agent writes the prose; `new` writes the front
matter and the index entry.

Then delete `.okf/handoffs/` and its line in `.okf/index.md`, and run:

```
kmctl check --fix
```

kmctl v2.1 does not refuse a leftover folder: `kmctl check` treats it as
a section the repository added, and the `review_due` tool lists an expired
page in it like any other page. Deleting it keeps an agent from reading
old notes as current.

### 2. Point kmctl's entry at v2.1.0

In `apm.yml`, set kmctl's `ref` to the new tag:

```yaml
dependencies:
  apm:
    - git: https://github.com/JasperHG90/kmctl.git
      path: packages/kmctl/apm
      ref: v2.1.0
```

### 3. Install

```
uvx --from apm-cli==0.39.3 apm install
```

At user scope, run `uvx --from apm-cli==0.39.3 apm install -g`.

### 4. Run kmctl init

In a repository, run:

```
kmctl init
```

It refreshes the kmctl block in `CLAUDE.md` and `AGENTS.md`, dropping the
`.okf/handoffs/` row, and keeps every other file.

### 5. Move the action to v2.1.0

Change every `uses: JasperHG90/kmctl@` line in your workflows to
`uses: JasperHG90/kmctl@v2.1.0`.

### In a project made from the starter

Do step 1, commit, then run `just upgrade v2.1.0`. It moves `kmctl_ref`
in `apm.yml`, the justfile and the workflows, installs the CLI, and runs
`apm install` and `kmctl init`.

## Check it worked

Run `kmctl doctor` (with `--scope user` for a user-scope install). No line
should say `fail`.

Start a new session: the briefing has no line about handoffs.
