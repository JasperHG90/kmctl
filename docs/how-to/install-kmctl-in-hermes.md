---
description: "Install kmctl's briefing and skills in Hermes Agent with hermes plugins install, connect the MCP servers, upgrade and remove it."
stale_after: 2027-04-01
sources:
  - resource: "packages/kmctl/apm/plugin.yaml"
  - resource: "packages/kmctl/apm/__init__.py"
---

# Install kmctl in Hermes

[Hermes Agent](https://github.com/NousResearch/hermes-agent) installs kmctl
with its own plugin command. A new Hermes session in a repository with an
`.okf/` folder then starts with the kmctl briefing. Every session can load
kmctl's two skills, `kmctl:decision-gaps` and `kmctl:write-docs`. You connect
the MCP servers yourself, because a Hermes plugin that adds a briefing cannot
bring them.

## Before you start

- Hermes Agent. These steps were tried on v1.1.2.
- [uv](https://docs.astral.sh/uv/) and `git` on your PATH.
- The `kmctl` command on your PATH. Install it as step 1 of
  [Install kmctl in opencode](install-kmctl-in-opencode.md) shows; the
  command is the same.
- A repository set up with `kmctl init`. In any other folder the plugin adds
  no briefing.

## Steps

### 1. Install the plugin

```
hermes plugins install JasperHG90/kmctl/packages/kmctl/apm --enable
```

Hermes warns that the source is not from its catalog, then reports the plugin
as installed and enabled. This installs the newest commit on kmctl's `main`
branch. To install one exact commit, add `--ref` and its full SHA.

### 2. Connect kmctl's MCP server

```
hermes mcp add kmctl -- kmctl mcp
```

Hermes lists the nine tools and asks whether to enable them. Hermes runs this
server outside your repository, so each tool needs the repository's absolute
path; the briefing gives it to the agent.

### 3. Connect okf's MCP server (optional)

okf's server searches and reads one `.okf/` bundle. Add one entry for each
repository, with a name of its own and the absolute path of its `.okf/`:

```
hermes mcp add okf-myproject -- uv run https://raw.githubusercontent.com/scaccogatto/okf-skills/a8b96420de90d102c43cda1693d01ec4f925f2ab/servers/okf_mcp.py /home/me/myproject/.okf
```

Without it, the agent reads the files in `.okf/` directly.

### 4. Install okf's skills (optional)

```
hermes skills install scaccogatto/okf-skills/skills/okf
hermes skills install scaccogatto/okf-skills/skills/backfill
```

Hermes' scanner blocks okf's other two skills, `validate` and `visualize`.

## Check it worked

```
hermes plugins list --plain --no-bundled
hermes mcp list
```

The first lists `kmctl` as enabled, the second lists the servers you added.
Then start a new session in your repository and ask what the kmctl briefing
says. When there is no briefing, look for `no kmctl briefing` in
`~/.hermes/logs/agent.log`; the line gives the reason. `kmctl doctor` does not
check Hermes.

## Upgrade

Upgrade the `kmctl` command, then the plugin:

```
hermes plugins update kmctl
```

New sessions use the new version. Hermes also updates plugins by itself: its
gateway applies new commits from kmctl's `main` unless you turn that off for
all plugins with `hermes plugins auto-update off`, or installed this one with
`--ref`.

## Remove

```
hermes plugins remove kmctl
hermes mcp remove kmctl
hermes mcp remove okf-myproject
hermes skills uninstall okf
hermes skills uninstall backfill
```

Leave out the last three when you skipped steps 3 and 4.
