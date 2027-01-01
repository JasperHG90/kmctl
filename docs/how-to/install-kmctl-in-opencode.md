---
description: "Install kmctl's skills, agents, MCP servers and briefing into opencode from a kmctl checkout, and check it with kmctl doctor."
stale_after: 2027-03-31
sources:
  - resource: "scripts/install_opencode.py"
  - resource: "opencode/kmctl.js"
  - resource: "packages/kmctl/src/kmctl/doctor.py"
---

# Install kmctl in opencode

opencode is not an [APM](https://microsoft.github.io/apm) target, so kmctl
installs into it with its own installer, run from a kmctl checkout
(ADR 0090). The install gives an opencode session kmctl's six skills
(`decision-gaps`, `write-docs`, and okf's `okf`, `validate`, `backfill`,
`visualize`), okf's two agents (`bundle-weaver`, `event-analyzer`), the two
MCP servers (`kmctl` and `bundle`), and the kmctl session briefing. Nothing
is written to your `opencode.json`: the plugin registers all of it through
opencode's plugin API.

## Before you start

- [opencode](https://opencode.ai) 2.0.24 or later; older releases do not
  load the plugin.
- [uv](https://docs.astral.sh/uv/) and `git` on your PATH.
- Network access to github.com: the installer downloads okf's four skills
  at the commit kmctl pins.
- A checkout of the kmctl repository, which the installer runs from.

## Steps

### 1. Install the kmctl CLI

The briefing the plugin prints runs the `kmctl` command, so install the CLI
yourself first:

```
uv tool install git+https://github.com/JasperHG90/kmctl@v1.5.0#subdirectory=packages/kmctl
```

### 2. Stage the payload and link the plugin

From the kmctl checkout:

```
uv run python scripts/install_opencode.py
```

Each line says what the install did. On a first run every line says
`staged:` or `linked:`:

```
staged: ~/.local/share/kmctl/opencode/wiring.json
staged: ~/.local/share/kmctl/opencode/kmctl.js
staged: ~/.local/share/kmctl/opencode/skills/decision-gaps/SKILL.md
...
linked: ~/.config/opencode/plugins/kmctl.js -> ~/.local/share/kmctl/opencode/kmctl.js
```

The payload sits in `$XDG_DATA_HOME/kmctl/opencode` (by default
`~/.local/share/kmctl/opencode`); one symlink points at the plugin in
`$XDG_CONFIG_HOME/opencode/plugins/`. Re-running is safe: a second run over
an unchanged install reports `ok:` for every file and changes nothing. A
payload an earlier install already marked (its `wiring.json`) is the
installer's own, so a re-run replaces what changed - that is how an upgrade
lands. Elsewhere the installer refuses, by name, a staged path that already
holds bytes it did not write; move that file aside and re-run. It downloads
everything before it writes, so a run that fails on the network changes
nothing.

To install into a directory of your choosing instead, pass `--dest`:

```
uv run python scripts/install_opencode.py --dest DIR
```

The payload lands in `DIR/payload` and the link in `DIR/plugins/kmctl.js`;
nothing is written outside `DIR`. A relative `DIR` is taken from the folder
you run the installer in. opencode loads the plugin from there only when `DIR`
is a folder it reads, such as a project's `.opencode`. Do not combine that with
the default install: opencode would load the plugin twice.

### 3. Start opencode and check it worked

Start opencode in any folder. The session picks up the six skills, the two
agents and the two MCP servers, and its first prompt carries the kmctl
briefing. Then check the install:

```
kmctl doctor
```

The `opencode.install` check reads the files the installer wrote and reports
`ok opencode.install: the opencode install is present at .../kmctl/opencode, linked once, opencode <version>`.
It fails on a stale payload (re-run step 2 after upgrading kmctl), a plugin
linked twice, which loads it twice, or an opencode older than 2.0.24; it warns,
not fails, when `opencode` is not on its PATH. It finds a `--dest` install only
in the project's `.opencode` or your opencode config folder. With no install at
all it passes: opencode is not required.

All your projects share the default install's payload. In a project that pins another kmctl
release, `kmctl doctor` runs that release, so it warns, not fails, when another
one staged the payload. Run it in a folder that pins no kmctl to check the
payload against the kmctl on your PATH. A `--dest` install in a project's own
`.opencode` is not shared: stage it from the release that project pins, or
doctor fails it there.

## To remove it

```
uv run python scripts/install_opencode.py --uninstall
```

That removes the link and the payload, and nothing else: your other plugin
links and `opencode.json` stay as they are.

## Upgrading

After each kmctl release, upgrade the CLI (step 1), check out the same tag and
re-run step 2. Until you do, `kmctl doctor` fails `opencode.install` (or warns,
in a project that pins another release; see step 3), naming the release that
staged the payload.