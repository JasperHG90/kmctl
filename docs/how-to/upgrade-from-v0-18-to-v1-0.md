---
description: "Move a repository on kmctl v0.18 to v1.0: switch the install from APM 0.33.0 to 0.39.3, replace the CLI verbs that left, drop handoffs, and change a workflow that runs the audit."
stale_after: 2027-03-01
sources:
  - action.yml
  - packages/kmctl/apm/apm.yml
  - packages/kmctl/src/kmctl/__init__.py
  - packages/kmctl/src/kmctl/mcp_server.py
  - packages/kmctl/src/kmctl/doctor.py
  - starter/justfile.jinja
  - copier.yml
---

# Upgrade from v0.18 to v1.0

v1.0 keeps in the CLI only the verbs people and scripts run, and gives
agents the rest through an MCP server. It installs with APM 0.39.3, drops
handoffs, and replaces the scheduled CI audit with one that rereads a pull
request. This page takes a repository on v0.18 to v1.0.0 in one pass.

What changes for you:

- **The install switches APM once.** v1.0 installs with APM 0.39.3. An
  install made with APM 0.33.0, as every v0.18 install is, cannot move to
  0.39.3 in place: you uninstall with 0.33.0 and install with 0.39.3
  (steps 2 to 4). After that, upgrades are the usual steps.
- **A smaller CLI.** `kmctl update`, `kmctl plugin patch`, `kmctl verify`,
  `kmctl summary ack` and the `new`, `mv`, `review`, `decision`,
  `handoffs` and `schema` verbs are gone. Agents use kmctl's MCP server
  for those (step 7).
- **Fewer skills.** kmctl's package ships two skills, `decision-gaps` and
  `write-docs`. `continue`, `handoff`, `audit`, `architecture-review`,
  `decision-log-review`, `practices-review` and the `kmctl-auditor` agent
  are gone; the install removes them. To audit docs against the code, use
  kmaudit or the knowledge audit in CI.
- **okf comes in as four skills**, `okf`, `validate`, `backfill` and
  `visualize`, and kmctl ships copies of okf's two agents,
  `bundle-weaver` and `event-analyzer`, for Claude Code. kmctl's rules name
  okf's `validate` skill by that name, not `okf:validate`. okf's Stop check
  no longer runs.
- **Handoffs are gone**: no `handoff` kind, no `handoffs` tool, and no
  handoff lines in the briefing (step 1).
- **The audit in CI changed.** A workflow that runs the action's audit mode
  on a schedule fails until you change it (step 8).

## Before you start

- The repository is on kmctl v0.18: kmctl's entry in `apm.yml` has
  `ref: v0.18.0` (or another v0.18 tag), and `apm.lock.yaml` says
  `apm_version: 0.33.0`.
- `uv` is on your PATH; the steps run both APM releases through `uvx`.
- The working tree is clean, so you can review what the upgrade changes.

Do not keep the old `apm.lock.yaml` and do not delete it. With it kept,
APM 0.39.3 stops, because okf's new skill folders would overwrite files
the old okf package owns. With it deleted, APM forgets what it wrote, and
the old inline session hook stays in Claude Code's `settings.json` beside
the new one. Uninstalling with APM 0.33.0 (step 3) removes the old files
cleanly.

## Steps

### 1. Keep what matters from `.okf/handoffs/`, then delete it

Skip this step if your repository has no `.okf/handoffs/` folder.

Read each page in `.okf/handoffs/`. Most describe work that is done or
dropped and need nothing. When one holds something still worth knowing,
write it up as a practice (a lesson) or a proposal (a design not yet
built) in `.okf/practices/` or `.okf/proposals/`. Then delete
`.okf/handoffs/` and its line in `.okf/index.md`, and commit.

kmctl v1.0 does not refuse a leftover folder: `kmctl check` treats it as a
section the repository added. Deleting it keeps an agent from reading old
notes as current.

### 2. Install the v1.0 CLI

```
uv tool install --force 'git+https://github.com/JasperHG90/kmctl@v1.0.0#subdirectory=packages/kmctl'
```

### 3. Uninstall kmctl's package with APM 0.33.0

From the repository root:

```
uvx --from apm-cli==0.33.0 apm uninstall github.com/JasperHG90/kmctl/packages/kmctl/apm
```

For a user-scope install, add `-g`. This takes kmctl's entry out of
`apm.yml` (at user scope, `~/.apm/apm.yml`) and removes everything the
package installed, okf's package included.

Then delete the files listed in
[Remove what kmctl v0.18 and older wrote](#remove-what-kmctl-v018-and-older-wrote)
that your repository has.

In a project made from the starter, go on to
[In a project made from the starter](#in-a-project-made-from-the-starter)
now.

### 4. Put kmctl's entry back at v1.0.0 and install with APM 0.39.3

Add the entry to `dependencies.apm` in `apm.yml` again, with the new tag:

```yaml
dependencies:
  apm:
    - git: https://github.com/JasperHG90/kmctl.git
      path: packages/kmctl/apm
      ref: v1.0.0
```

Then install:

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

v1.0's package adds a second MCP server, `kmctl`, which runs `kmctl mcp`;
agents use it for the verbs that left the CLI (step 7). If your `apm.yml`
limits which packages may run MCP servers, check whether
`uvx --from apm-cli==0.39.3 apm approve --pending` lists kmctl's package;
approve it with `apm approve` and the name it lists, and run `apm install`
again.

### 6. Move the action to v1.0.0

Change every `uses: JasperHG90/kmctl@` line in your workflows to
`uses: JasperHG90/kmctl@v1.0.0`.

### In a project made from the starter

After step 3, which takes kmctl's entry out of `apm.yml` where copier
would then meet a conflict, put the file back. If `.copier-answers.yml`
lists `opencode` under `harnesses`, delete that line: v1.0.0 has no
OpenCode harness. When it was the only one, put `claude` (or
`antigravity`) in its place, since the list cannot be empty. Commit, leaving the tree clean for copier, then
upgrade:

```
git checkout -- apm.yml
git commit -am "Uninstall kmctl's package with APM 0.33.0"
just upgrade v1.0.0
just init
```

`just upgrade` moves `kmctl_ref` in `apm.yml`, the justfile, the
workflows and `.copier-answers.yml`, moves the APM the justfile runs to
0.39.3, installs the v1.0.0 CLI and runs `apm install`. It runs the v0.18
recipe, which `just` read before copier rewrote the justfile, so it does
not run `kmctl init`; `just init` does, refreshing the kmctl block in
`CLAUDE.md` and `AGENTS.md`. Together they replace steps 4 to 6. If your `apm.yml` limits
which packages may run MCP servers, read the end of step 5, then go on to
step 7.

### 7. Replace calls to the verbs that left the CLI

The starter's own files call none of these. Change any script, recipe or
workflow of your own that calls one:

| v0.18 | v1.0 |
|---|---|
| `kmctl plugin patch` | `apm install`, then `kmctl init` |
| `kmctl update` | `kmctl init` |
| `kmctl decision accept N` | `kmctl accept N` |
| `kmctl new ...`, `kmctl mv`, `kmctl review due`, `kmctl decision supersede`, `kmctl decision candidates`, `kmctl schema` | the MCP tools `new`, `mv`, `review_due`, `supersede`, `candidates` and `schema`: ask your agent |
| `kmctl handoffs` | nothing: handoffs are gone (step 1) |
| `kmctl verify` | nothing: review due compares each page with its own last commit, so a committed edit to the page takes it off the list (from v1.4 it skips a deprecated concept) |
| `kmctl summary ack` | nothing: the summary is best-effort and no check reads it. Delete `.okf/.acks/` |

`kmctl --help` lists what the CLI keeps: `init`, `check`, `briefing`,
`accept`, `doctor` and `mcp`.

### 8. Change a workflow that runs the audit

A v0.18 audit job ran `mode: audit` on a `schedule` or a `workflow_dispatch`,
and a `publish` job opened an issue with its report. In v1.0, audit mode
stops with an error on a `schedule`, and on a `workflow_dispatch` without
the `base` input; `publish` posts to a pull request. Delete both jobs. The
inputs they used (`audit`, `prompt`, `prompt_file`, `context`, `skills`,
`system_prompt_file`, `issue_title` and `mention`) are gone.

To audit pull requests instead, in a project made from the starter, run:

```
uvx copier update --data pr_audit=true
```

and answer its questions about the model and the endpoint. It adds
`.github/workflows/knowledge-audit.yml` and `knowledge-audit-pending.yml`.
Then add the model's API key as the repository secret `AUDIT_API_KEY`; until
you do, the audit fails and says so. In any other repository, follow
[step 5 of Install the plugin and the CI action](install-the-plugin-and-the-ci-action.md#5-optional-turn-on-the-audit).

A checks workflow that passes `summary:` keeps working: GitHub warns about
an input the action no longer has. Remove the line to drop the warning.

### Remove what kmctl v0.18 and older wrote

v0.18 and older releases wrote files of their own, beside what APM
installed, and APM's uninstall does not remove them. If your repository
has them, delete them by hand:

- `.agents/plugins/kmctl/`
- in `.opencode/`: `plugins/kmctl.js`, the four rules under `rules/`
  (`diagrams-stay-current.md`, `docs-layout.md`,
  `manifesto-invariants.md`, `okf-bundle.md`), and the `kmctl-auditor`,
  `bundle-weaver` and `event-analyzer` agents under `agents/` if their
  front matter has `mode: subagent`
- the `.opencode/rules/*.md` entry in `opencode.json`'s `instructions`

OpenCode is no longer a target.

## What changes with no action from you

- `mode: checks` runs `kmctl check` alone; ask your agent for the pages due
  for review.
- A ready pull request fails on the draft decisions it adds, and
  on each record it adds whose `verified` entry names no person, but
  never on drafts already on the base branch. To accept a draft from the pull request,
  see [Accept or drop draft decisions before review](accept-or-drop-draft-decisions-before-review.md).
- Accepting a draft writes `status: stable` and a `verified` entry naming
  the person.
- `kmctl check` warns when a decision record a change adds runs long; see
  [Decide whether a choice needs a decision record](decide-whether-a-choice-needs-a-decision-record.md).
- `kmctl check --fix --base origin/main` moves a branch's decision record
  whose number the base branch took to the next free number; see
  [Keep decision numbers unique](keep-decision-numbers-unique.md).
- kmctl writes nothing to `.okf/log.md`; an existing log stays as it is.

## Check it worked

- `kmctl --version` prints `kmctl 1.0.0`.
- `kmctl doctor` (with `--scope user` for a user-scope install) reports no
  failed check. Until the APM switch is done, doctor fails `claude.hook` or
  `antigravity.hook` on the old inline hook, and `antigravity.okf-stop` on
  the okf Stop handler APM 0.33.0 wrote into `.agents/hooks.json`.
- `kmctl check` passes.
- A new session prints the briefing, with no line about handoffs and no
  missing okf skill.
- On the next pull request, the `knowledge` job passes.
- No workflow still runs the action with `mode: audit` on a `schedule`, or on
  a `workflow_dispatch` without `base`.
