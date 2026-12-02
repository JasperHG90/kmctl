---
description: "Switch a kmctl v1.0 install made with APM 0.33.0 to APM 0.39.3 once: uninstall with the old APM, install with the new, then run kmctl init; six skills are gone."
stale_after: 2027-03-02
sources:
  - packages/kmctl/apm/apm.yml
  - packages/kmctl/src/kmctl/doctor.py
  - starter/justfile.jinja
  - copier.yml
---

# Upgrade from v1.0 to v2.0

kmctl v2.0 installs with APM 0.39.3. APM 0.39 refuses the hook command
kmctl v1.0 shipped and parks okf's package as a Claude Code plugin, so on
v1.0 a fresh 0.39 install gets no session briefing and none of okf's
skills. v2.0 ships its hook as a script and brings okf as four plain
skills. An install made with APM 0.33.0 cannot move to 0.39.3 in place, so
it switches once, as below. After that, upgrades are the usual steps.

What changes for you:

- `kmctl update` is gone. Run `apm install`, then `kmctl init` in a
  repository; `kmctl init` refreshes the kmctl block and keeps every other
  file.
- okf installs as four skills, `okf`, `validate`, `backfill` and
  `visualize`, and kmctl ships copies of okf's two agents,
  `bundle-weaver` and `event-analyzer`, for Claude Code. kmctl's rules
  name okf's `validate` skill by that name, not `okf:validate`.
- kmctl's package ships two skills, `decision-gaps` and `write-docs`.
  `continue`, `handoff`, `audit`, `architecture-review`,
  `decision-log-review`, `practices-review` and the `kmctl-auditor` agent
  are gone; `apm install` removes them. Handoffs still work: ask your agent
  to write one with kmctl's `new` tool (kind `handoff`), or to list live
  ones with its `handoffs` tool. To audit docs against the code, use
  kmaudit or the knowledge audit in CI.
- okf's Stop check no longer runs in Claude Code. It only ever blocked in
  a bundle whose `.okf/index.md` sets `upkeep: enforced`, and kmctl ships
  no Stop hook of its own (invariant I1, ADR 0075).

## Before you start

- The install was made with APM 0.33.0, at kmctl v1.0.0 or older. Your
  `apm.lock.yaml` says `apm_version: 0.33.0`.
- `uv` is on your PATH; the steps run both APM releases through `uvx`.
- The working tree is clean, so you can review what the switch changes.

Do not keep the old `apm.lock.yaml` and do not delete it. With it kept,
APM 0.39.3 stops, because okf's new skill folders would overwrite files
the old okf package owns. With it deleted, APM forgets what it wrote, and
v1.0's inline hook stays in Claude Code's `settings.json` beside the new
one. Uninstalling with APM 0.33.0 removes the old files cleanly.

## Steps

### 1. Install the v2.0 CLI

```
uv tool install --force 'git+https://github.com/JasperHG90/kmctl@v2.0.0#subdirectory=packages/kmctl'
```

### 2. Uninstall kmctl's package with APM 0.33.0

From the repository root:

```
uvx --from apm-cli==0.33.0 apm uninstall github.com/JasperHG90/kmctl/packages/kmctl/apm
```

For a user-scope install, add `-g`:

```
uvx --from apm-cli==0.33.0 apm uninstall -g github.com/JasperHG90/kmctl/packages/kmctl/apm
```

This takes kmctl's entry out of `apm.yml` (at user scope,
`~/.apm/apm.yml`) and removes everything the package installed, okf's
package included.

### 3. Put kmctl's entry back at v2.0.0

Add the entry to `dependencies.apm` again, with the new tag:

```yaml
dependencies:
  apm:
    - git: https://github.com/JasperHG90/kmctl.git
      path: packages/kmctl/apm
      ref: v2.0.0
```

### 4. Install with APM 0.39.3

```
uvx --from apm-cli==0.39.3 apm install
```

At user scope, run `uvx --from apm-cli==0.39.3 apm install -g`.

### 5. Run kmctl init

In a repository, run:

```
kmctl init
```

It refreshes the kmctl block in `CLAUDE.md` and `AGENTS.md` and keeps
every other file. There is nothing to run at user scope.

### In a project made from the starter

Run step 2. It takes kmctl's entry out of `apm.yml`, where copier would
then meet a conflict, so put the file back and commit, leaving the tree
clean for copier:

```
git checkout -- apm.yml
git commit -am "Uninstall kmctl's package with APM 0.33.0"
just upgrade v2.0.0
```

`just upgrade` moves `kmctl_ref` in `apm.yml` and the justfile, moves the
APM the justfile runs to 0.39.3, installs the CLI and runs `apm install`
and `kmctl init`.

### Coming from before v1.0

`kmctl update` used to remove what older releases wrote. If your
repository still has them, delete them by hand:

- `.agents/plugins/kmctl/`
- in `.opencode/`: `plugins/kmctl.js`, the four rules under `rules/`
  (`diagrams-stay-current.md`, `docs-layout.md`,
  `manifesto-invariants.md`, `okf-bundle.md`), and the `kmctl-auditor`,
  `bundle-weaver` and `event-analyzer` agents under `agents/` if their
  front matter has `mode: subagent`
- the `.opencode/rules/*.md` entry in `opencode.json`'s `instructions`

Also follow
[Upgrade from v0.18 to v1.0](upgrade-from-v0-18-to-v1-0.md) for the
changes v1.0 made.

## Check it worked

Run `kmctl doctor` (with `--scope user` for a user-scope install). No line
should say `fail`. Until the switch is done, doctor fails `claude.hook` or
`antigravity.hook` on v1.0's inline hook, and `antigravity.okf-stop` on
the okf Stop handler APM 0.33.0 wrote into `.agents/hooks.json`, each with
a fix pointing here. `claude.okf-skills` and `claude.okf-agents` (and
`antigravity.okf-skills`) pass once okf's skills and agents are in place.

Start a new session: the briefing prints as before, and lists no missing
okf skill.
