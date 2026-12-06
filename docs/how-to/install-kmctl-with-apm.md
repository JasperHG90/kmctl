---
description: "Add kmctl's APM package to apm.yml, install it with APM, then run kmctl init."
verified:
  - by: human:jasper
    at: 2026-11-27T20:44:03Z
---

# Install kmctl with APM

This page adds kmctl's APM package to a repository's `apm.yml`, for a
repository that already manages its agent files with
[APM](https://microsoft.github.io/apm), the Agent Package Manager, or one
that will. The package holds kmctl's two skills, its four
knowledge rules, the SessionStart hook that prints the kmctl briefing,
okf's MCP server, `bundle`, and kmctl's own MCP server, `kmctl`, and brings
okf's four skills (`okf`, `validate`, `backfill`, `visualize`) and copies
of okf's two agents. APM installs, upgrades and removes it; `kmctl init`
sets up the repository's knowledge once. kmctl supports Claude Code and
Antigravity.

[Install the plugin and the CI action](install-the-plugin-and-the-ci-action.md)
walks through the same install with sample output and the CI action. Keep
in mind:

- **The kmctl CLI.** The hook runs `kmctl briefing`, so you install the CLI
  yourself, in step 1, at the same tag as the package.
- **Approval.** APM installs the hooks and MCP server unless your `apm.yml`
  limits which packages may run them (an `executables:` block, or the older
  `allowExecutables:`). If it does, `apm approve --pending` lists kmctl's
  package; approve it with `apm approve`.
- **Antigravity.** APM writes no agents for Antigravity.
- **The hook.** The SessionStart hook runs a script, `kmctl-briefing.sh`,
  that APM copies with the other hook files and points at for each harness.
  It never blocks a session, even when `kmctl` is missing.

How the APM install below was run: with APM 0.39.3 in a scratch
repository, installing the package from a local git server that held this
repository's files, and with okf's skills from GitHub.
`packages/kmctl/tests/test_apm_package.py` runs the same install.

## Before you start

- [uv](https://docs.astral.sh/uv/) and `git` on your PATH.
- APM 0.39.3. Without it on your PATH,
  `uvx --from apm-cli==0.39.3 apm` runs it through uv; write that wherever
  this page says `apm`. To put it on your PATH, run `uv tool install apm-cli`.
- A git repository to install into.
- Network access to github.com: the kmctl repository is public, so APM
  needs no token for it. A private dependency of your own needs one; APM's
  [authentication guide](https://microsoft.github.io/apm/consumer/authentication)
  lists every source it reads.

## Steps

### 1. Install the kmctl CLI

```
uv tool install git+https://github.com/JasperHG90/kmctl@v1.3.0#subdirectory=packages/kmctl
```

Releases after v0.12.2 build kmctl from the repository's `packages/kmctl`
folder: to install one, change the tag in the line above to it and add
`#subdirectory=packages/kmctl` after the tag. v0.12.2 and older build from
the repository root, as written.

One kmctl on your PATH serves every repository. When a repository's
`apm.lock.yaml` pins another kmctl release, the kmctl on PATH runs that
pinned release through `uvx`, at the commit the lock records, so each
repository runs its own kmctl, hooks and skills included. uv keeps each
pinned release after its first run, so later runs are as fast and work
offline. Install a newer CLI when you want its own fixes, never once per
repository. In such a repository `kmctl --version` prints the pinned
version and says where it comes from, for example
`kmctl 0.10.0 (pinned by apm.lock.yaml; kmctl 0.11.0 is on PATH)`.
A kmctl at v0.12.2 or older on your PATH cannot run a pin to a later
release, because it looks for kmctl at the repository root; install a newer
CLI first.

### 2. Add the kmctl package

Add the package to `dependencies.apm` in the repository's `apm.yml`, with
`ref` set to the tag of the CLI, `v` and what `kmctl --version` prints:

```yaml
dependencies:
  apm:
    - git: https://github.com/JasperHG90/kmctl.git
      path: packages/kmctl/apm
      ref: vX.Y.Z
```

Releases after v0.12.2 keep the package in `packages/kmctl/apm`; for
v0.12.2 and older, write `path: apm`.

and then, from the repository root, install it for your harnesses and run
`kmctl init`:

```
apm install --target claude
kmctl init
```

Use `--target antigravity` for Antigravity, or `--target claude,antigravity`
for both. APM writes the SessionStart hook into `.claude/settings.json`
and okf's MCP server, `bundle`, and kmctl's, `kmctl`, into `.mcp.json`,
along with the skills, agents and rules. kmctl's server runs `kmctl mcp`
through `uvx` at the package's release tag, so it matches the skills
([MCP tools](../reference/mcp-tools.md)). For Antigravity it writes the
skills, rules, SessionStart hook, `bundle` and `kmctl` into `.agents/`, and
no agents. `kmctl init` writes `docs/`, the `.okf/` bundle and the kmctl
block in `CLAUDE.md` and `AGENTS.md`, keeping files that exist; it never
runs APM itself.

For Claude Code at user scope, for every repository, put the entry in
`~/.apm/apm.yml` and run `apm install -g --target claude`. Antigravity
installs per repository only.

### 3. Start a new session

Start a new Claude Code session in the repository. Claude Code asks once
whether to use the `bundle` and `kmctl` servers from `.mcp.json`. The SessionStart
hook prints the kmctl briefing at the start of each session.

For Antigravity, trust the repository root: open it in the IDE and accept
the trust prompt, or run `agy` there and choose "Yes, I trust this folder".
Antigravity loads `.agents/` only from a trusted folder.

> [!NOTE]
> Antigravity cancels the dialog of kmctl's `accept` tool at once, and
> Claude Code in VS Code shows none, so the tool cannot ask you to accept a
> decision there. Once you say accept in chat, the agent runs
> `kmctl accept N` itself, naming you by your `gh` login. Or commit the
> suggestion on the pull request.

## Check it worked

APM writes kmctl's two skills to `.claude/skills/` (`decision-gaps`,
`write-docs`) next to okf's (`okf`, `validate`, `backfill`, `visualize`),
okf's two agents to `.claude/agents/` (`bundle-weaver.md`,
`event-analyzer.md`), and the rules to `.claude/rules/`. In the repository, run:

```
kmctl briefing
```

It prints the same briefing the hook prints. If it says `kmctl: command not
found`, go back to step 1.

When a newer release is out than the one `apm.lock.yaml` pins, the briefing
ends with a line saying so, such as "kmctl v0.8.0 is out; this project pins
v0.7.0", and the agent tells you. kmctl reads the newest release from
`kmctl/latest-release` in your cache folder (`$XDG_CACHE_HOME`, by default
`~/.cache`), which a background `git ls-remote` refreshes once a day, so no
session start waits on the network. Set `KMCTL_NO_UPDATE_CHECK=1` to turn
it off. If the briefing says the pinned kmctl is not installed yet, run
`apm install` again, or the `uvx` command it
names: a session hook never waits for uv to build a release. `kmctl doctor` checks the hook (`claude.hook`),
okf's MCP server (`claude.okf-mcp`) and kmctl's (`claude.kmctl-mcp`, and
`antigravity.kmctl-mcp` for Antigravity) and okf's skills
(`claude.okf-skills`) along with the rest, and the briefing names any okf
skill that is missing; when one is
missing, check whether `apm approve --pending` lists kmctl's package.

To upgrade a repository, set `ref` to the new tag and run `apm install`
again, then `kmctl init` to refresh the kmctl block. An install made with
APM 0.33.0 (kmctl v0.18 or older) needs a one-time switch first:
[Upgrade from v0.18 to v1.0](upgrade-from-v0-18-to-v1-0.md). Moving from v0.12.2 or older to a later
release, also change `path: apm` to `path: packages/kmctl/apm`; the kmctl
on PATH then runs the new pinned release. To remove the package, run
`apm uninstall` on kmctl's entry. The steps, with the name `apm uninstall` takes, are in
[Install the plugin and the CI action](install-the-plugin-and-the-ci-action.md#7-to-remove-kmctl).
After `apm uninstall -g`, APM leaves `bundle` in your user
`.claude.json`; remove it with:

```
claude mcp remove bundle --scope user
```

## Upgrade from v0.12

kmctl moved into the repository's `packages/kmctl` folder after v0.12.2.
A repository pinned to v0.12.2 or older moves to a later release in this
order; a project made from the starter does it with `just upgrade vX.Y.Z`.

1. Install the new CLI first, since a kmctl at v0.12.2 or older looks for
   kmctl at the repository root and cannot run a later pin:
   `uv tool install --force 'git+https://github.com/JasperHG90/kmctl@vX.Y.Z#subdirectory=packages/kmctl'`.
2. In `apm.yml`, change kmctl's entry from `path: apm` to
   `path: packages/kmctl/apm` with `ref: vX.Y.Z`.
3. Run your `apm install` line, then `kmctl init`.
4. Run `kmctl doctor` last. It runs the release `apm.lock.yaml` names, so
   before `apm install` it would still check the old release.

The GitHub Action and the pre-commit hook change only their tag.

## Older installs

An install an older kmctl patched holds `.agents/plugins/kmctl/`, and
files for a harness kmctl no longer supports. Delete them by hand;
[Upgrade from v0.18 to v1.0](upgrade-from-v0-18-to-v1-0.md#remove-what-kmctl-v018-and-older-wrote) lists them.
