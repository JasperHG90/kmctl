---
description: "Move a repository on kmctl v0.18 to v1.0: the install, the CLI verbs that left, and the CI workflows that need changes."
stale_after: 2027-03-01
sources:
  - action.yml
  - packages/kmctl/src/kmctl/__init__.py
  - packages/kmctl/src/kmctl/mcp_server.py
  - starter/justfile.jinja
  - copier.yml
---

# Upgrade from v0.18 to v1.0

v1.0 keeps in the CLI only the verbs people and scripts run, gives agents
the rest through an MCP server, and replaces the scheduled CI audit with one
that rereads a pull request. Most repositories upgrade with the usual steps.
A workflow that runs the action's audit mode must change, or it fails.

## Before you start

- The repository is on kmctl v0.18: kmctl's entry in `apm.yml` has
  `ref: v0.18.0` (or another v0.18 tag).
- The working tree is clean, so you can see and review what the upgrade
  changes.

## Steps

### 1. Upgrade the install

In a project made from the starter, run:

```
just upgrade v1.0.0
```

This moves `kmctl_ref` to v1.0.0 in `apm.yml`, in the `uses:` line of
`.github/workflows/ci.yml` and in the justfile, changes the justfile's
`kmctl plugin patch` to `kmctl update`, installs the v1.0.0 CLI, and runs
`apm install` and `kmctl update`. Go on to step 2.

In any other repository:

1. Install the CLI at the new tag:

   ```
   uv tool install --force git+https://github.com/JasperHG90/kmctl@v1.0.0#subdirectory=packages/kmctl
   ```

2. Set `ref: v1.0.0` in kmctl's entry in `apm.yml`, then run the
   `apm install` line you installed with and `kmctl update`, for example:

   ```
   uvx --from apm-cli==0.33.0 apm install --target claude
   kmctl update
   ```

3. Change every `uses: JasperHG90/kmctl@` line in your workflows to
   `@v1.0.0`.

### 2. Check kmctl's MCP server

v1.0's package adds a second MCP server, `kmctl`, which runs `kmctl mcp`.
Agents use it for the verbs that left the CLI (step 3). Run:

```
kmctl doctor
```

When `claude.kmctl-mcp` (or `antigravity.kmctl-mcp`) fails, do what its
fix line says. If the server is missing and your `apm.yml` limits which
packages may run MCP servers, check whether
`uvx --from apm-cli==0.33.0 apm approve --pending` lists kmctl's package;
approve it with `apm approve` and the name it lists, and run `apm install`
again.

### 3. Replace calls to the verbs that left the CLI

The starter's own files call none of these. Change any script, recipe or
workflow of your own that calls one:

| v0.18 | v1.0 |
|---|---|
| `kmctl plugin patch` | `kmctl update` |
| `kmctl decision accept N` | `kmctl accept N` |
| `kmctl new ...`, `kmctl mv`, `kmctl review due`, `kmctl decision supersede`, `kmctl decision candidates`, `kmctl handoffs`, `kmctl schema` | the MCP tools `new`, `mv`, `review_due`, `supersede`, `candidates`, `handoffs` and `schema`: ask your agent |
| `kmctl verify` | nothing: review due compares each page with its own last commit, so a committed edit to the page takes it off the list |
| `kmctl summary ack` | nothing: the summary is best-effort and no check reads it. Delete `.okf/.acks/` |

`kmctl --help` lists what the CLI keeps: `init`, `update`, `check`,
`briefing`, `accept`, `doctor` and `mcp`.

### 4. Change a workflow that runs the audit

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

## What changes with no action from you

- `mode: checks` runs `kmctl check` alone; ask your agent for the pages due
  for review.
- A ready pull request fails only on the draft decisions it adds, not on
  drafts already on the base branch. To accept a draft from the pull request,
  see [Accept or drop draft decisions before review](accept-or-drop-draft-decisions-before-review.md).
- Accepting a draft writes `status: stable` and a `verified` entry naming
  the person.
- `kmctl check` warns when a decision record a change adds runs long; see
  [Decide whether a choice needs a decision record](decide-whether-a-choice-needs-a-decision-record.md).
- kmctl writes nothing to `.okf/log.md`; an existing log stays as it is.
- `kmctl update` takes out the okf Stop hook APM writes for Antigravity, and
  OpenCode is no longer a target.

## Check it worked

- `kmctl --version` prints `kmctl 1.0.0`.
- `kmctl doctor` reports no failed check.
- `kmctl check` passes.
- On the next pull request, the `knowledge` job passes.
- No workflow still runs the action with `mode: audit` on a `schedule`, or on
  a `workflow_dispatch` without `base`; the action refuses such a job and it
  fails.
