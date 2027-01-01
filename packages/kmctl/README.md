<p align="center">
  <img src="../../docs/assets/logo.png" alt="kmctl logo: an owl with glasses holding a folder, next to the word kmctl" width="480">
</p>

# kmctl

![Lifecycle: stable](https://img.shields.io/badge/lifecycle-stable-brightgreen)
[![CI](https://github.com/JasperHG90/kmctl/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/JasperHG90/kmctl/actions/workflows/ci.yml?query=branch%3Amain)
[![kmctl release](https://img.shields.io/github/v/release/JasperHG90/kmctl?filter=v*&sort=semver&label=release)](https://github.com/JasperHG90/kmctl/releases/latest)
[![License: MIT](https://img.shields.io/github/license/JasperHG90/kmctl)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)](pyproject.toml)

kmctl keeps a repository's knowledge current: `docs/` for people who use the
project and an `.okf/` knowledge bundle for people and agents working on it.
At the start of every Claude Code session its plugin gives the agent a
briefing on where knowledge lives and which skills to use; the rules for writing knowledge come with its package. Its GitHub Action checks indexes and links on every pull request
at no model cost, and an opt-in audit agent rereads the pages each pull request may
have outdated and comments on them, without changing anything.

New to kmctl? [Start here](../../docs/start-here.md): install it, what your
agent captures on its own, and what you do at each point, on one page.

kmctl lives in the kmctl repository beside
[kmaudit](../kmaudit/README.md), which checks what a folder of markdown docs
claims against the code. The two work well together and install apart.

## Install

Two ways, depending on whether the repository exists yet. Click one to open
it.

<details>
<summary><strong>Install with copier</strong>: start a new repository</summary>

kmctl-starter, the [copier](https://copier.readthedocs.io/) template in this
repository (`copier.yml` and `starter/`), sets one up with `docs/`, `.okf/`
and kmctl's package for your agent harness (Claude Code, Antigravity or
both). It needs [uv](https://docs.astral.sh/uv/) and
[just](https://just.systems/):

```
uvx copier copy gh:JasperHG90/kmctl my-project
cd my-project
git init
just bootstrap
```

Move to another kmctl release with `just upgrade vX.Y.Z`.
[Start a repository with kmctl-starter](../../docs/how-to/start-a-repository-with-kmctl-starter.md)
lists what it asks, what it writes, and how to move a project made from the
old kmctl-starter repository.

</details>

<details>
<summary><strong>Install without copier</strong>: add kmctl to an existing repository</summary>

### You need

- [uv](https://docs.astral.sh/uv/) and `git`. uv installs the kmctl CLI and
  runs APM (Agent Package Manager), so you need not install APM. Keep uv
  installed: okf's MCP server, which the package adds, runs with `uv run`.
- Claude Code, Antigravity (the IDE or the `agy` CLI), or both.

### 1. Install the kmctl CLI

```
uv tool install git+https://github.com/JasperHG90/kmctl@v1.5.0#subdirectory=packages/kmctl
```

One install serves every repository: when a repository's `apm.lock.yaml`
pins another kmctl release, the kmctl on PATH runs that pinned release
through `uvx`. The session briefing says when a newer release is out.

### 2. Set up the repository

In the repository root:

```
kmctl init
```

It writes `docs/`, a starter `.okf/` bundle and a short block in `AGENTS.md`
or `CLAUDE.md`, and keeps any file that already exists. The exceptions are
its own block and entries: in a bundle from an older kmctl, it adds the
index entries for the pages it adds, such as `.okf/summary.md`. It writes
no `.okf/log.md`; git history is the record of changes.

### 3. Add kmctl's package to `apm.yml`

Add kmctl's entry to `apm.yml` in the repository root. A new `apm.yml`
looks like this:

```yaml
name: my-project
version: 0.1.0
dependencies:
  apm:
    - git: https://github.com/JasperHG90/kmctl.git
      path: packages/kmctl/apm
      ref: vX.Y.Z
```

Set `ref` to `v` and your kmctl version (`kmctl --version` prints it), so
the package matches the CLI. Releases after v0.12.2 keep the package in
`packages/kmctl/apm`; for v0.12.2 and older, write `path: apm`. Commit
`apm.yml` and `apm.lock.yaml`.

APM installs the package's hooks and MCP server unless `apm.yml` limits
which packages may run them, with an `executables:` block (or the older
`allowExecutables:`). If yours does, `apm approve --pending` lists kmctl's
package; approve it with `apm approve`.

> **Warning: uninstall the okf plugin first.** kmctl's package brings okf's
> four skills (`okf`, `validate`, `backfill`, `visualize`), copies of its
> two agents and its MCP server, `bundle`. If you also have the okf plugin
> for Claude Code (`okf@scaccogatto`), you get okf twice: its skills and a
> second okf MCP server. Remove it at each scope it is installed at:
>
> ```
> claude plugin uninstall okf@scaccogatto --scope user
> claude plugin uninstall okf@scaccogatto --scope project
> ```

### 4. Install it for your harness

APM installs kmctl's skills and the okf skills, the knowledge rules, a
session hook that prints kmctl's briefing at the start of every session,
okf's MCP server (`bundle`), which lets the agent search `.okf/`, and
kmctl's own MCP server (`kmctl`), through which the agent writes knowledge
and asks you to accept a decision
([MCP tools](../../docs/reference/mcp-tools.md)). `uvx` runs kmctl's server
at the package's release tag, and `kmctl doctor` checks it. The session
hook is a small script, `kmctl-briefing.sh`, that APM copies next to the
other hooks; it never blocks a session. In a repository, run `kmctl init`
after the first `apm install`: it writes `docs/`, the `.okf/` bundle and
the kmctl block in `CLAUDE.md`.

#### Claude Code

```
uvx --from apm-cli==0.39.3 apm install --target claude
kmctl init
```

Start a new Claude Code session. To install for every repository instead,
put the entry in `~/.apm/apm.yml` and run
`uvx --from apm-cli==0.39.3 apm install -g --target claude`.

#### Antigravity

```
uvx --from apm-cli==0.39.3 apm install --target antigravity
kmctl init
```

APM writes the skills, rules, hook and MCP servers into `.agents/`. It
writes no agents for Antigravity.

Antigravity loads `.agents/` only from a folder you trust, so trust the
repository root once:

- In the IDE, open the repository folder and accept the trust prompt.
- With the CLI, run `agy` in the repository root and choose
  "Yes, I trust this folder".

Antigravity installs per repository only; there is no user-scope install.

> [!NOTE]
> Antigravity cancels the accept dialog at once, and Claude Code in VS Code
> shows none, so the agent cannot ask you in a dialog there. Once you say
> accept in chat, the agent runs `kmctl accept N` itself, naming you by your
> `gh` login. Or commit the suggestion on the pull request.

#### Both

```
uvx --from apm-cli==0.39.3 apm install --target claude,antigravity
kmctl init
```

Then trust the folder in Antigravity, as above. `kmctl doctor` checks the
install; each `fail` line names its fix.

### Upgrade

Set `ref` in `apm.yml` to the new tag and run your `apm install` line
again; the kmctl on PATH then runs the new pinned release. Install a newer CLI only for its own fixes, except when you move
from v0.12.2 or older, as below. A project made from the starter does all
of it with `just upgrade vX.Y.Z`. From v0.18 to v1.0, follow
[Upgrade from v0.18 to v1.0](../../docs/how-to/upgrade-from-v0-18-to-v1-0.md),
which includes the one-time switch from APM 0.33.0 to 0.39.3. From v1.3
to v1.4, follow [Upgrade from v1.3 to v1.4](../../docs/how-to/upgrade-from-v1-3-to-v1-4.md),
which has you commit the first `kmctl check --fix` on its own.

From v0.12.2 or older to a later release, kmctl moved into the repository's
`packages/kmctl` folder, so the steps change and their order matters:

1. Install the new CLI first. A kmctl at v0.12.2 or older looks for kmctl
   at the repository root and cannot run a later pin:

   ```
   uv tool install --force 'git+https://github.com/JasperHG90/kmctl@vX.Y.Z#subdirectory=packages/kmctl'
   ```

2. In `apm.yml`, change kmctl's entry from `path: apm` to the new path and
   tag:

   ```yaml
   - git: https://github.com/JasperHG90/kmctl.git
     path: packages/kmctl/apm
     ref: vX.Y.Z
   ```

3. Run your `apm install` line.
4. Run `kmctl doctor` to check the install. It runs the release the lock
   names, so run it last, after `apm install` has moved the lock.

The GitHub Action (`uses: JasperHG90/kmctl@vX.Y.Z`) and the pre-commit
hook (`rev: vX.Y.Z`) change only their tag. The action's `mode: audit`
is unchanged.
[kmaudit](../kmaudit/README.md) is a new, separate package that checks
what a folder of docs claims against the code; install it apart if you
want it.

### Remove

```
uvx --from apm-cli==0.39.3 apm uninstall github.com/JasperHG90/kmctl/packages/kmctl/apm
```

The name ends with the entry's `path`: for a release at v0.12.2 or older it
is `github.com/JasperHG90/kmctl/apm`. For a user-scope install, run
`apm uninstall -g` with the same name, then
`claude mcp remove bundle --scope user`, because APM leaves okf's MCP
server in your user `.claude.json`.

An install an older kmctl patched also holds `.agents/plugins/kmctl/`, and
files for a harness kmctl no longer supports; delete them by hand
([Upgrade from v0.18 to v1.0](../../docs/how-to/upgrade-from-v0-18-to-v1-0.md#remove-what-kmctl-v018-and-older-wrote)
lists them).
The steps with the CI action are in
[Install the plugin and the CI action](../../docs/how-to/install-the-plugin-and-the-ci-action.md).

</details>

## Why

Agents write code faster than anyone updates the documents around it. The
design page stops matching the code, a decision quietly gets reversed, and the
next agent works from the stale version. No hook can tell whether a page is
still true; that takes judgment. So kmctl does two things instead:

- **It puts the right knowledge in front of the agent** at the start of each
  session: where knowledge lives and how to write it. What is due for review
  it lists when you ask, not at session start.
- **It audits.** In CI, a separate agent rereads the pages a pull request
  may have outdated and reports what no longer holds; on request,
  [kmaudit](../kmaudit/README.md) checks what the pages claim against the
  code. Both report; a person decides.

## Where knowledge lives

| Kind | Where | Reader |
|---|---|---|
| Docs for people who use the project | `docs/`, sorted into `tutorials/`, `how-to/`, `reference/` and `explanation/` | users |
| Decisions, architecture, practices, proposals | `.okf/`, an OKF v0.2 bundle | people and agents working on the project |
| Repeatable tasks | skills | agents |
| Standing guidance | rules in `.claude/rules/` or `.agents/rules/`, by harness | agents |

## What you get

- **The `kmctl` CLI**, for people and scripts, with six commands: `init`
  sets a repository up and refreshes it after `apm install`,
  `check` checks that indexes and links agree, `briefing` prints the session
  briefing, `accept` accepts a decision no person has accepted yet, `doctor` checks the install,
  and `mcp` serves kmctl's MCP server.
- **An MCP server**, `kmctl mcp`, through which the agent creates decisions,
  docs pages and other concepts with their index entries, renames and
  supersedes them, checks its work, lists what is due for review, the open
  drafts and the changes no decision may cover, and asks
  you to accept a decision ([MCP tools](../../docs/reference/mcp-tools.md)).
- **An APM package** for Claude Code and Antigravity, which
  [APM](https://microsoft.github.io/apm) installs: a skill for writing
  `docs/` pages, a skill that finds unrecorded decisions, okf's skills and
  agents, the knowledge rules, both MCP servers, and one SessionStart hook
  that prints the briefing.
- **A GitHub Action** that runs `kmctl check` on every pull request for free,
  and an opt-in audit that, on a pull request, rereads each `.okf/` and
  `docs/` page whose sources the pull request changed and posts one comment.

## Quick start

### With an agent

Install kmctl's package for Claude Code as in [Claude Code](#claude-code),
then start a Claude Code session in the repository. The session opens with a `kmctl briefing`: where knowledge lives
and which skills to use. In a repository with no
`.okf/` yet, the briefing says so and points the agent at `kmctl init`. Until
the manifesto is written and `.okf/architecture/` has a page, the briefing
tells the agent to fill them in with you before any other work. Ask:

> Set this repository up with kmctl.

The agent runs `kmctl init`, which writes `docs/`, a starter `.okf/` bundle
and a `CLAUDE.md` block. Start a new session afterwards so the agent loads
the block. Then ask in plain words:

- "Fill in the manifesto from the code." The agent drafts
  `.okf/manifesto.md`: what the project is for, its invariants and values.
  The values are yours; check them.
- "Record that we store data in SQLite, and why." The agent calls the `new`
  tool of kmctl's MCP server, which writes the front matter and index entry;
  the agent writes the prose. A choice like this one, about how the project is
  built, gets a record; a product feature does not
  ([Decide whether a choice needs a decision record](../../docs/how-to/decide-whether-a-choice-needs-a-decision-record.md)).
- "Write a how-to for backing up the database." The `write-docs` skill files
  it under `docs/how-to/` with the `new` tool, and `check` with `fix` lists it
  in that folder's generated `README.md`.
- "Which decisions since v0.13.0 never got a record?" The `decision-gaps`
  skill judges each change kmctl's `candidates` tool lists and reports the
  ones that made a decision no record covers. It writes nothing; you decide
  which become records
  ([Find unrecorded decisions](../../docs/how-to/find-unrecorded-decisions.md)).
- "Which draft decisions are on this branch?" before you mark a pull request
  ready. The agent explains each draft, and on your yes asks you to accept it
  in a dialog (where none shows, it runs `kmctl accept N` for you), or you
  run `kmctl accept N` or click Commit suggestion on the pull request. Drafts
  may be pushed: CI fails a pull request only once it is ready while a draft
  it adds is left
  ([Accept or drop draft decisions before review](../../docs/how-to/accept-or-drop-draft-decisions-before-review.md)).
- "Fix the decision number clash." when CI says main took your record's
  number. The agent runs `check` with `fix` and `base`, which moves your
  record to the next free number and rewrites the links to it
  ([Keep decision numbers unique](../../docs/how-to/keep-decision-numbers-unique.md)).

### By hand

```
kmctl init                       # docs/, a starter .okf/ bundle and a CLAUDE.md block
kmctl check                      # indexes agree with their folders, links resolve
kmctl check --fix                # also rewrite the generated docs/ folder indexes
kmctl check --no-drafts          # also fail on draft and unaccepted decisions
kmctl accept 12                  # accept decision 12, as yourself
kmctl doctor                     # check the tools and the install
```

`kmctl init` keeps files that already exist, except the kmctl block, which it
replaces with this release's, and `.gitattributes`, to which it adds only the
union merge lines for the `.okf/` log and indexes that it lacks, so run it
again after an upgrade to refresh the block. New decisions,
docs pages and other concepts come from the agent, through kmctl's MCP
server. The
knowledge rules come with kmctl's APM package. Every command takes `--help`,
and most take `--json` for scripts and agents. The
[tutorial](../../docs/tutorials/get-started-with-kmctl.md) walks through this in one
sitting.

To run `kmctl check` on every commit, add kmctl's `kmctl-check` hook to your
`.pre-commit-config.yaml`; `args: [--fix]` rewrites the folder indexes as you
commit:

```yaml
repos:
  - repo: https://github.com/JasperHG90/kmctl
    rev: vX.Y.Z  # the kmctl version you run; the hook needs a release after 0.3.0
    hooks:
      - id: kmctl-check
        args: [--fix]
```

## Works better with an adversarial reviewer

kmctl works better when an adversarial reviewer checks the agent's work
before you accept it. A second agent, starting fresh, reads the change
against what was asked, the repository's rules and its `.okf/` knowledge, and
catches what the first agent missed: a decision it never recorded, a diagram
it left stale, a test that proves nothing.

The copier template offers both: answer yes to `adversarial_review` (the
default). It writes the rule into `AGENTS.md` and, for Claude Code, adds the
agent to `apm.yml`.

In an existing repository, add
[`adversarial-reviewer`](https://github.com/JasperHG90/skills/blob/main/agents/adversarial-reviewer.agent.md)
and the rule that tells the agent to call it after each task to `apm.yml`:

```yaml
dependencies:
  apm:
    - jasperhg90/skills/agents/adversarial-reviewer.agent.md
    - jasperhg90/skills/rules/adversarial-reviews.instructions.md
```

Then run `apm install`. The agent lands in `.claude/agents/` and the rule
in `.claude/rules/`. Only Claude Code can load the agent APM installs;
without it, the rule has the agent use a general sub-agent.

## What it does not do

kmctl cannot force knowledge to stay true. An agent can read the briefing and
still forget to update a decision, and an audit can miss drift. kmctl makes
stale knowledge visible and cheap to find. It also stops at the edge of one
repository: sharing skills across repositories, searching across projects
and syncing to a central place are left to other tools. See
[Where kmctl fits in knowledge management](../../docs/explanation/where-kmctl-fits-in-knowledge-management.md).

## Documentation

The [docs index](../../docs/README.md) links each folder's index. The pages:

- Tutorial: [Get started with kmctl](../../docs/tutorials/get-started-with-kmctl.md)
- Tutorial: [Audit your repository with the agent](../../docs/tutorials/audit-your-repository-with-the-agent.md)
- How-to: [Install the plugin and the CI action](../../docs/how-to/install-the-plugin-and-the-ci-action.md)
- How-to: [Install kmctl with APM](../../docs/how-to/install-kmctl-with-apm.md)
- How-to: [Install kmctl in opencode](../../docs/how-to/install-kmctl-in-opencode.md)
- How-to: [Install kmctl in Hermes](../../docs/how-to/install-kmctl-in-hermes.md)
- How-to: [Decide whether a choice needs a decision record](../../docs/how-to/decide-whether-a-choice-needs-a-decision-record.md)
- How-to: [Find unrecorded decisions](../../docs/how-to/find-unrecorded-decisions.md)
- How-to: [Accept or drop draft decisions before review](../../docs/how-to/accept-or-drop-draft-decisions-before-review.md)
- How-to: [Keep decision numbers unique](../../docs/how-to/keep-decision-numbers-unique.md)
- Reference: [Commands](../../docs/reference/commands.md)
- Reference: [Decision records](../../docs/reference/decision-records.md)
- Reference: [MCP tools](../../docs/reference/mcp-tools.md)
- Explanation: [Why one hook and report-only audits](../../docs/explanation/why-one-hook-and-report-only-audits.md)
- Explanation: [Where kmctl fits in knowledge management](../../docs/explanation/where-kmctl-fits-in-knowledge-management.md)
- Explanation: [Who decides a decision record](../../docs/explanation/who-decides-a-decision-record.md)
- Explanation: [What you do and when](../../docs/explanation/what-you-do-and-when.md)
