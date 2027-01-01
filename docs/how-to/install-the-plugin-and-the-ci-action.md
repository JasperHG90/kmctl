---
description: "Add kmctl's skills, rules, session hook and MCP server for Claude Code or Antigravity with APM, and the GitHub Action, with the opt-in audit."
verified:
  - by: human:jasper
    at: 2026-11-27T20:44:03Z
  - by: human:jasper
    at: 2026-11-29T10:15:20Z
  - by: human:jasper
    at: 2026-11-30T06:42:35Z
---

# Install the plugin and the CI action

This page adds kmctl to one repository: kmctl's skills and
knowledge rules for Claude Code, Antigravity or both, with a session hook that
gives every session a briefing on where knowledge lives, and the GitHub
Action, which checks docs/ and .okf/ on every pull
request. A last, optional step turns on the LLM audit of each pull request.

How the commands below were run:

- `kmctl doctor` was run with kmctl 1.0 in a scratch repository, with
  `CLAUDE_CONFIG_DIR` and `HOME` pointed at scratch folders so no real
  Claude Code config was touched. Before the install, uv's cache held no
  APM yet; then APM 0.39.3 installed kmctl's package from a local copy of
  this repository for both harnesses, and `kmctl init` ran. Folder paths
  are shortened to `…/`.
- The workflow files are quoted from this repository's `action.yml` and its
  shipped workflows, `.github/workflows/ci.yml` (its `knowledge` job) and
  `.github/workflows/knowledge-audit.yml`. Those steps run only on GitHub, so
  their output on GitHub is not shown. The job summary shown in step 4 comes
  from running the script the action runs, `action/knowledge-ci.sh`, locally,
  and the refusal in step 5 from running `action/agent.py` locally.

## Before you start

- [uv](https://docs.astral.sh/uv/) and `git` on your PATH.
- Claude Code, or Antigravity (Google's agent IDE and its `agy` CLI).
- APM (Agent Package Manager), which installs kmctl's package. You need not
  install it: `uvx --from apm-cli==0.39.3 apm` runs it through uv, as the
  steps below do. If APM is on your PATH, write `apm` instead. APM needs a
  GitHub token with access to the kmctl repository; see
  [Install kmctl with APM](install-kmctl-with-apm.md#before-you-start).
- A git repository set up with `kmctl init`. If you have not done that, follow
  [Get started with kmctl](../tutorials/get-started-with-kmctl.md) first.
- For the CI action: the repository on GitHub.

## Steps

### 1. Install kmctl

```
uv tool install git+https://github.com/JasperHG90/kmctl@v1.5.0#subdirectory=packages/kmctl
```

### 2. Install kmctl's skills and hook in the repository

Add kmctl's package to `apm.yml` in the repository root, at the tag of the
kmctl you installed (`kmctl --version` prints it; put `v` before it). A new
`apm.yml` looks like this:

```yaml
name: my-project
version: 0.1.0
dependencies:
  apm:
    - git: https://github.com/JasperHG90/kmctl.git
      path: packages/kmctl/apm
      ref: vX.Y.Z
```

Releases after v0.12.2 keep the package in `packages/kmctl/apm`; for
v0.12.2 and older, write `path: apm`.

In an existing `apm.yml`, add only the entry under `dependencies.apm`. If
it limits which packages may run hooks and MCP servers (an `executables:`
block, or the older `allowExecutables:`), `apm approve --pending` lists
kmctl's package; approve it with `apm approve`.

Then, from the repository root, install the package with APM and run
`kmctl init`:

```
uvx --from apm-cli==0.39.3 apm install --target claude
kmctl init
```

`kmctl init` refreshes the kmctl block in `CLAUDE.md` to name
`.claude/rules/`, keeps the files that are already there, and prints:

```
updated CLAUDE.md (kmctl block)
kept    docs/README.md (already there)
kept    .okf/index.md (already there)
kept    .okf/manifesto.md (already there)
kept    .okf/summary.md (already there)
kept    .gitattributes (already there)
Next: start a new agent session, then kmctl doctor
```

APM writes kmctl's two skills and okf's four to `.claude/skills/`,
okf's two agents (`bundle-weaver`, `event-analyzer`) to
`.claude/agents/`, the four knowledge rules to `.claude/rules/`, the
hook script to `.claude/hooks/claude/kmctl-briefing.sh` and the
SessionStart hook that runs it into `.claude/settings.json`, and
okf's MCP server, `bundle`, and kmctl's, `kmctl`, into `.mcp.json`. Commit `apm.yml` and
`apm.lock.yaml`; APM adds its download folder, `apm_modules/`, to
`.gitignore`.

To install for every repository instead, put the entry in
`~/.apm/apm.yml` and run:

```
uvx --from apm-cli==0.39.3 apm install -g --target claude
```

Running `kmctl init` again changes nothing. A repository an older kmctl
patched may still hold `.agents/plugins/kmctl/` and files for a harness
kmctl no longer supports; see
[Install kmctl with APM](install-kmctl-with-apm.md#older-installs).

#### For Antigravity

From the repository root:

```
uvx --from apm-cli==0.39.3 apm install --target antigravity
kmctl init
```

APM writes kmctl's two skills and okf's four to `.agents/skills/`, the
four knowledge rules to `.agents/rules/`, okf's MCP server, `bundle`, and
kmctl's, `kmctl`, to `.agents/mcp_config.json`, and kmctl's SessionStart
hook to `.agents/hooks.json`: it runs `sh "./hooks/antigravity/kmctl-briefing.sh"`,
a script APM copies under `.agents/hooks/`, which prints
`kmctl briefing --format antigravity`. kmctl writes no agents for
Antigravity and ships no Stop hook. okf's MCP server runs with `uv run`, so
it needs `uv` on PATH wherever Antigravity runs. Antigravity installs per
repository only, so there is no user-scope install for it.

For both harnesses at once:

```
uvx --from apm-cli==0.39.3 apm install --target claude,antigravity
kmctl init
```

Antigravity loads a repository's `.agents/` only once you trust the
folder. In the IDE, open the repository folder and accept its trust prompt.
With the CLI, run `agy` in the repository root and choose "Yes, I trust
this folder". Trust matches the exact folder, so trust the repository root.

### 3. Start a new session

Start a new Claude Code session in the repository. Claude Code asks once
whether to use the `bundle` server from `.mcp.json`. The SessionStart
hook prints `kmctl briefing` at the start of each session.

For Antigravity, open the trusted repository folder and start a new
session. The SessionStart hook in `.agents/hooks.json` adds the same
briefing to the session.

Then run `kmctl doctor` in the repository. It checks every piece the
install left and prints one `ok` or `fail` line each; see
[Check it worked](#check-it-worked).

### 4. Add the checks workflow

Create `.github/workflows/knowledge.yml`. This is the `knowledge` job of
the shipped `.github/workflows/ci.yml`, with `uses: ./` (which only works
inside kmctl's own repository) replaced by the action's repository and a
ref, and `actions/checkout@v4` in place of the pinned commit SHA:

```yaml
name: knowledge

on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  knowledge:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: JasperHG90/kmctl@v1.5.0
```

The ref is a release tag, `vX.Y.Z`. Keep it the same as the tag you
installed kmctl from in step 1.

`fetch-depth: 0` gives `kmctl check --base` the history it needs to compare
the branch with its base. Per `action.yml`, this default `checks` mode installs
kmctl, runs `kmctl check` alone, writes its report to the job summary, and
fails when `kmctl check` fails. It does not list what is due for review; ask
your agent for that when you want it (ADR 0070). It needs no API key.

The reasons for a failure are in the job summary, not the job log. When the
job fails, the log ends with an error that names the command that failed and
gives a link to the run's summary page, for example
`kmctl check failed; the reasons are on the run's summary page: https://github.com/OWNER/REPO/actions/runs/ID/attempts/1`.

On a pull request that is ready for review, it runs
`kmctl check --no-drafts --base origin/<base branch>`, so a draft decision
the pull request adds fails the job, and so does a record it adds with
another status but no `verified` entry naming a person (check `unaccepted`),
such as one set to `stable` by hand. A draft already on the base branch never
fails it, even when the pull request edits that draft, for example when
kmctl's `mv` tool rewrites a link inside it (ADR 0072). Accept or drop those
drafts with `kmctl accept` once, from a checkout. A draft pull request and a
push to `main` pass with drafts. The `ready_for_review` type in
`on.pull_request` makes GitHub run the job again when you mark a pull request
ready; without it, the drafts are only checked on the next push. Set the
action's `drafts` input to `fail` to fail on drafts everywhere, also on a
push, or to `pass` to never check them.

**Accept a draft from the pull request.** Add a `suggest` job to the same
workflow. On each push to a pull request it posts one review comment per
draft decision the pull request adds, and per added record that no person
has accepted, whatever its status. The comment quotes the record's
Decision sentence, links the whole record at the pull request's head, and
holds a suggested change that accepts it as the pull request's author. The
author clicks **Commit suggestion**, which makes a commit under their own
name and runs CI again. The commit writes the same bytes as
`kmctl accept`, because both come from the same kmctl function.

```yaml
  suggest:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: JasperHG90/kmctl@v1.5.0
        with:
          mode: suggest
```

The job needs `pull-requests: write` to post, and runs no code from the pull
request: kmctl comes from the action's own checkout. A second push does not
post the comment again while GitHub still shows it as current; once a push
changes the lines it suggests, GitHub marks it outdated and the next run
posts a new one. GitHub lets a suggestion change only lines in the pull
request's diff. When the diff does not show a draft's status line, as for a
draft renamed without other changes, the job posts a comment on the file
instead, naming the `kmctl accept` command to run. A draft that is not
filled in (an empty section, or a `TODO`, `TBD` or `FIXME` outside code)
gets no suggestion: the job posts one file comment that names what is
missing, edits it while that changes, and deletes it and posts the
suggestion once the record is filled in. A pull request
from a fork or from Dependabot gets a read-only token, so the job prints a
notice, posts nothing and passes; its author accepts from a checkout.

**Renumber a clashing decision.** The same `suggest` job also comments on
each decision record the pull request adds whose number the base branch has
since given to another record. A suggestion cannot rename a file, so the
comment says how to fix it from a checkout of the branch: run
`git fetch origin` and `kmctl check --fix --base origin/main`, or ask your
coding agent "Renumber this to NNNN". Both move the record to the next free
number and rewrite the links to it. A later run edits the comment when the
number to move to changes. Once the clash is gone it marks the comment
resolved and minimizes it, so the pull request keeps the record; if GitHub
refuses the minimize, it deletes the comment.
[Keep decision numbers unique](keep-decision-numbers-unique.md) says how to
stop a duplicate reaching main.

The `pending` and `suggest` modes skip a draft pull request: each prints a
line saying so, posts nothing and passes. They run when the pull request is
marked ready for review, so keep `ready_for_review` in the workflow's
`pull_request` types. A `workflow_dispatch` run with explicit inputs is not a
pull request event and always runs. `mode: checks` still runs on a draft.

**Require the check with branch protection.** The `knowledge` job fails a
ready pull request on a draft it adds, but GitHub still lets it merge unless
you require the job. Whether to require it is your choice. To do so, open the
repository's Settings, Rules, Rulesets (or Branches, for a classic branch
protection rule), add a rule for `main`, turn on **Require status checks to
pass**, and add `knowledge`, the job's id. Leave `suggest` out: it posts
comments and checks nothing.

The job never fails because `.okf/summary.md` lags behind a concept: the
summary is best-effort, and the agent updates it when a change makes it
wrong (ADR 0069). It warns only when the summary runs over 500 words.

Run locally on the repository from the tutorial, with two decisions, the script behind this step
writes this summary and exits 0:

````
## kmctl check

Draft decisions pass here (drafts: fail-when-ready).

```
all checks passed
```
````

To also check in CI that the committed agent files match `apm.lock.yaml`,
add a job that runs APM's audit, the one that fits your harnesses:

- `uvx --from apm-cli==0.39.3 apm audit --ci` passes on a clean install,
  for Claude Code and Antigravity alike: kmctl changes nothing APM
  installs.
- Or run the install check: a frozen install on the fresh checkout, then
  fail if git sees any change:

```
uvx --from apm-cli==0.39.3 apm install --frozen
test -z "$(git status --porcelain)" || { git status --porcelain; exit 1; }
```

It works because the project commits what APM installs (ADR 0030), so a
committed hand edit to an installed skill shows as a change. Run it
only on a clean checkout, as CI has: on a working tree, the frozen install
overwrites an uncommitted edit without a word. A project made from the
starter template has it as `just check-install`, and its workflow runs it in
an `install` job.

### 5. Optional: turn on the audit

Audit mode sends pages and code from your repository to a model, so it is
off unless you add it. Per `action.yml`, it runs `action/agent.py`, a small
agent built on [PydanticAI](https://ai.pydantic.dev), on a pull request from
the same repository, and does one thing
([ADR 0060](../../.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md)).
It lists every page under `.okf/` and `docs/` with an entry in
its `sources`, a plain path or a `resource:` mapping, that names a file the pull request changed, compared with the
base branch from the commit where the two split. That takes in decisions
(drafts the pull request adds too), architecture pages, practices and docs
pages, and leaves out deprecated and superseded decisions, the log and
`index.md` pages. A model then rereads each page against the change.
When no page names a changed file, the agent writes an empty report and
calls no model, so that run costs nothing.

The report lists each page the agent checked and what it compared it
against, and has a finding only for a mismatch: the claim (`path:line`), the
lines that contradict it and a suggested fix. For a stable decision, whose
existing text is never rewritten, the fix is a dated
line under `## Corrections`, one line per stale fact, a
superseding record (a new draft decision) when the decision itself changed,
or a change to the code; for any other page, an edit. The summary ends with the
pages that still hold. The script
checks every citation: one that names a line the agent did not read or find
by search goes back to the agent, and after five retries the run fails with
no report. It writes its report to the job summary and keeps it as an
`agent-report` artifact (`report.json`, `report.md`, the full
`transcript.json`, and `history/` with every earlier report on the pull
request). A second job, with `mode: publish`, posts it as one
comment on the pull request when there is a finding at `low` or above (or
the severity you choose); each later run posts a new comment and hides the
previous one as outdated. A finding
never fails the check.

To try the agent on your machine first and learn to read its report, follow
[Audit your repository with the agent](../tutorials/audit-your-repository-with-the-agent.md).

The agent can only read, search and list files in your repository. It has no
shell, so text in the pull request cannot make it run a command. It is told
never to change, commit or push a file, and nothing it changes is committed:
the checkout keeps no credentials, and only the publish job gets a GitHub
token that can write. That job runs on a fresh runner and gets nothing from
the agent's job but the artifact.

It works with any provider. Name a PydanticAI provider in `model`, or give
`base_url` for any OpenAI-compatible endpoint: Ollama, Bifrost, OpenRouter, a
vendor's own API, or your own server.

| Input | What it is |
|---|---|
| `model` | Required. Without `base_url`, PydanticAI's `provider:model`, such as `openai:gpt-5` (set the provider's own key variable, such as `OPENAI_API_KEY`). With `base_url`, the model name the endpoint serves |
| `base_url` | an OpenAI-compatible endpoint's base URL, usually ending in `/v1` |
| `api_key_env` | with `base_url`, the name of the variable that holds the key; leave it out for an endpoint that takes no key |
| `timeout` | how long the agent may run; default `30m` |
| `call_timeout` | how long one model call may go without an answer; raise it for a slow model; default `2m` |
| `report_name` | the artifact's name: audit mode uploads it, publish mode downloads it, and previous mode downloads it from the run the last comment links; default `agent-report` |
| `base`, `head` | on a dispatch or an `issue_comment`, the pull request's base branch and head commit, from the previous job's outputs; on a `pull_request` they come from the event |

Previous mode, in a job of its own before the audit, takes `pr` (on a
dispatch, the pull request's number; on a `pull_request`, or a comment on
one, it comes from the event), `title` and `report_name`. It looks the pull
request up, refuses one that is closed, a draft, from a fork, or whose head
is not the dispatch's commit or the `pull_request` event's head, and sets
the outputs `pr`, `base` and `head`. On a `pull_request` event, which
nobody started by hand, a draft or a fork gets a notice and no outputs and
the job passes, so gate the audit job on the `head` output. A comment's run
sits on the default branch, so it compares no head there; check out its
`head` output instead.

Publish mode takes two more:

| Input | What it is |
|---|---|
| `min_severity` | the lowest severity (`info`, `low`, `medium` or `high`) the new comment lists; with nothing at or above it, a run posts only to follow up an earlier comment; default `low` |
| `title` | the comment's heading, which also marks it so the next run finds and hides it; default `Knowledge audit` |
| `pr` | on a dispatch, the pull request to post to, from the previous job's `pr` output |
| `head`, `audit_result` | with both, set the required `audit` commit status on `head`: success when `audit_result` is `success`, failure otherwise; needs `statuses: write` |

1. Add a repository secret named `AUDIT_API_KEY` with your provider's API
   key. Skip this for an endpoint that takes no key.
2. Create `.github/workflows/knowledge-audit.yml`. It uses DeepSeek V4.1
   Flash on [Ollama Cloud](https://ollama.com/library/deepseek-v4.1-flash),
   so `AUDIT_API_KEY` holds an Ollama API key; change `model` and
   `base_url` for another provider:

   ```yaml
   name: knowledge audit

   # A model rereads each .okf/ and docs/ page whose sources a pull request
   # changed. It runs when the pull request is marked ready, and again on a
   # /audit comment. By hand, on the pull request's branch:
   #   gh workflow run knowledge-audit.yml --ref BRANCH -f pr=NUMBER
   # Findings never fail the check; a refusal does.
   on:
     pull_request:
       types: [ready_for_review]
     issue_comment:
       types: [created]
     workflow_dispatch:
       inputs:
         pr:
           description: The pull request to audit; run on its branch.
           required: true

   # A composite action cannot set token permissions; the calling workflow does.
   permissions:
     contents: read

   # One run per pull request at a time; a comment that is not /audit gets a
   # group of its own, so it never queues behind a real run.
   concurrency:
     group: knowledge-audit-${{ (github.event_name != 'issue_comment' || startsWith(github.event.comment.body, '/audit')) && (inputs.pr || github.event.pull_request.number || github.event.issue.number) || format('comment-{0}', github.event.comment.id) }}
     cancel-in-progress: false

   jobs:
     # A member's comment on a pull request whose first line, trimmed, is
     # /audit or starts with "/audit " starts the audit, and gets an eyes
     # reaction.
     comment:
       if: >-
         github.event_name == 'issue_comment' &&
         github.event.issue.pull_request &&
         contains(fromJSON('["OWNER","MEMBER","COLLABORATOR"]'), github.event.comment.author_association) &&
         contains(github.event.comment.body, '/audit')
       runs-on: ubuntu-latest
       permissions:
         pull-requests: write
       outputs:
         run: ${{ steps.read.outputs.run }}
       steps:
         - id: read
           env:
             BODY: ${{ github.event.comment.body }}
           run: |
             line="${BODY#"${BODY%%[![:space:]]*}"}"
             line="${line%%$'\n'*}"
             line="${line%"${line##*[![:space:]]}"}"
             case "$line" in
               /audit | "/audit "*) echo "run=true" >> "$GITHUB_OUTPUT" ;;
               *) echo "run=false" >> "$GITHUB_OUTPUT" ;;
             esac
         - if: steps.read.outputs.run == 'true'
           continue-on-error: true
           env:
             GH_TOKEN: ${{ github.token }}
             ID: ${{ github.event.comment.id }}
           run: gh api -X POST "repos/${{ github.repository }}/issues/comments/$ID/reactions" -f content=eyes

     # Looks the pull request up, refuses one that is closed, a draft, from
     # a fork or not at the expected head, and hands the report of the run
     # the audit comment links to the audit job.
     previous:
       needs: comment
       if: ${{ !cancelled() && (github.event_name != 'issue_comment' || needs.comment.outputs.run == 'true') }}
       runs-on: ubuntu-latest
       permissions:
         contents: read
         pull-requests: read
         actions: read
       outputs:
         pr: ${{ steps.kmctl.outputs.pr }}
         base: ${{ steps.kmctl.outputs.base }}
         head: ${{ steps.kmctl.outputs.head }}
       steps:
         - uses: JasperHG90/kmctl@v1.5.0
           id: kmctl
           with:
             mode: previous
             pr: ${{ inputs.pr || github.event.pull_request.number || github.event.issue.number }}

     # Runs when previous resolved a head, or failed: a skipped job passes a
     # required check, so a refusal must fail here. Not named audit, so its
     # own check run never stands in for the audit status.
     audit:
       name: reread the pages
       needs: previous
       if: ${{ !cancelled() && (needs.previous.result == 'failure' || needs.previous.outputs.head != '') }}
       runs-on: ubuntu-latest
       steps:
         - name: Stop unless the pull request was resolved
           env:
             RESULT: ${{ needs.previous.result }}
           run: '[ "$RESULT" = success ] || { echo "previous job: $RESULT" >&2; exit 1; }'
         # The pull request's head: a comment's run sits on the default
         # branch. No token left in git config for the agent to read; full
         # history to find where the branch split from the base branch.
         - uses: actions/checkout@v4
           with:
             ref: ${{ needs.previous.outputs.head }}
             fetch-depth: 0
             persist-credentials: false
         - uses: JasperHG90/kmctl@v1.5.0
           timeout-minutes: 40
           env:
             AUDIT_API_KEY: ${{ secrets.AUDIT_API_KEY }}
           with:
             mode: audit
             base_url: https://ollama.com/v1
             model: deepseek-v4.1-flash
             api_key_env: AUDIT_API_KEY
             base: ${{ needs.previous.outputs.base }}
             head: ${{ needs.previous.outputs.head }}

     # A fresh runner that gets only the report, so nothing the agent
     # changed runs with the token.
     publish:
       needs: [previous, audit]
       if: ${{ !cancelled() && needs.previous.outputs.head != '' }}
       runs-on: ubuntu-latest
       permissions:
         contents: read
         pull-requests: write
         statuses: write
       steps:
         - uses: actions/checkout@v4
           with:
             persist-credentials: false
         - uses: JasperHG90/kmctl@v1.5.0
           with:
             mode: publish
             pr: ${{ needs.previous.outputs.pr }}
             head: ${{ needs.previous.outputs.head }}
             audit_result: ${{ needs.audit.result }}

     # A /audit comment's run ends with rocket when the audit and publish
     # succeeded, confused otherwise. No checkout, no secrets.
     outcome:
       needs: [comment, audit, publish]
       if: ${{ always() && github.event_name == 'issue_comment' && needs.comment.outputs.run == 'true' }}
       runs-on: ubuntu-latest
       permissions:
         pull-requests: write
       steps:
         - env:
             GH_TOKEN: ${{ github.token }}
             ID: ${{ github.event.comment.id }}
             AUDIT: ${{ needs.audit.result }}
             PUBLISH: ${{ needs.publish.result }}
           run: |
             content=confused
             if [ "$AUDIT" = success ] && [ "$PUBLISH" = success ]; then content=rocket; fi
             gh api -X POST "repos/${{ github.repository }}/issues/comments/$ID/reactions" -f content="$content"
   ```

A project made from the copier template gets this workflow by answering
yes to `pr_audit`
([Start a repository with kmctl-starter](start-a-repository-with-kmctl-starter.md)).

`timeout-minutes` on the step is a second limit after `timeout`, so a stuck
run cannot hold the runner for GitHub's six-hour default. A model call
that gives no answer within `call_timeout` is dropped and tried again, twice
at most. After that the run fails, with no report.

**It runs when the pull request is ready.** Marking a pull request ready
for review starts the audit on its head commit. To run it again, after a
push or to retry, comment `/audit` on the pull request, on the comment's
first line. The comment gets an eyes reaction when the run starts, then a
rocket when the audit and publish succeed, or a confused face when the
audit fails or is refused (GitHub has no check mark reaction). Runs on
one pull request go one at a time. Only an owner, member or collaborator
can start it this way. As a fallback, start it by hand on the pull
request's branch:

```
gh workflow run knowledge-audit.yml --ref BRANCH -f pr=NUMBER
```

or pick the branch and enter the number in the Actions tab.

A comment's run uses the workflow and secrets of your default branch, so
the audit job checks out the pull request's head, and the previous job
refuses a fork's pull request. The action runs its own `agent.py`, from
the pinned release, and only reads the pull request's files, so no code
from the pull request runs with the key.

**Make it required.** GitHub does not count a dispatched or commented run's
own check for a pull request, so the audit reports a **commit status** named
`audit` instead, which it does count. Add a second workflow,
`.github/workflows/knowledge-audit-pending.yml`, that marks it pending on
each push; its **Details** link opens the workflow's Run workflow button:

```yaml
name: knowledge audit pending
on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
permissions:
  statuses: write
jobs:
  # Not named audit: a green pull_request job named audit would pass the rule.
  mark:
    # A draft waits: ready_for_review marks it pending then.
    if: github.event.pull_request.head.repo.full_name == github.repository && !github.event.pull_request.draft
    runs-on: ubuntu-latest
    steps:
      - env:
          GH_TOKEN: ${{ github.token }}
        run: >-
          gh api -X POST "repos/${{ github.repository }}/statuses/${{ github.event.pull_request.head.sha }}"
          -f state=pending -f context=audit
          -f description="Comment /audit to run the knowledge audit"
          -f target_url="${{ github.server_url }}/${{ github.repository }}/actions/workflows/knowledge-audit.yml"
```

The publish job in the example above has `statuses: write` and passes
`head` and `audit_result`, so publish sets `audit` to success when the
audit ran and failure when it did not. Then, in your branch rules, mark
`audit` a required check. A push after a run sets it pending again, so the
pull request waits for a `/audit` comment. A draft pull request gets no pending
status until it is marked ready for review. (The action's `mode: pending`
does the same as the workflow above.)

The previous job refuses a pull request that is closed, a draft, from a
fork, or whose head is not the expected one (a dispatch on the wrong
branch, or a run that started before the latest push). The audit job then
fails, publish does not run, and the `audit` status stays pending, so the
pull request stays blocked. Marking a draft or a fork's pull request
ready is not a refusal: the previous job leaves a notice, and the audit
skips without a red check. A fork's pull request gets no pending status,
so a required `audit` blocks it. Publish runs only once the pull request was
resolved, and posts nothing when the audit failed.

**Each run starts from the last.** The `mode: previous` job, which needs
`pull-requests: read` and `actions: read`, finds the audit comment, follows
its run link and downloads that run's report; the audit job gets it as an
artifact of the same run, so it still holds no token. The agent answers each
earlier finding: still open, keeping its title, or fixed. It raises a new
finding only on a page that changed since the last report, or whose sources
did, and the run sends back any other. The comment then opens with what is
fixed, still open and new. The first run on a pull request, or one after a
rebase or force push that removed the last report's commit, starts fresh.

**Trace runs to an OpenTelemetry collector.** Tracing is off unless you turn
it on. The agent sends its traces over OTLP/HTTP to any collector, such as
MLflow, Phoenix, Langfuse or LangSmith, and reads only the standard
OpenTelemetry variables. Set them as a repository variable and secret, which
the starter's workflow passes to the audit step's `env`:

| Name | Kind | Value |
|---|---|---|
| `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | variable | the collector's traces URL; setting it turns tracing on |
| `OTEL_EXPORTER_OTLP_HEADERS` | secret | the collector's headers, as `key=value,key=value`: auth, and routing such as MLflow's experiment |

For example:

| Collector | `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | `OTEL_EXPORTER_OTLP_HEADERS` |
|---|---|---|
| MLflow 3.6 or later | `https://<mlflow server>/v1/traces` | `x-mlflow-experiment-id=<experiment id>` |
| Phoenix | `http://<phoenix host>:6006/v1/traces` | none, or its API key |
| LangSmith | `https://eu.api.smith.langchain.com/otel/v1/traces` | `x-api-key=<key>,Langsmith-Agent-Id=<agent>,Langsmith-Agent-Environment=production` |

The agent traces each run, model request and tool call, with the service
name `kmctl-audit` unless `OTEL_SERVICE_NAME` names another. A trace holds
their content: the prompt, every file the agent read and the model's
replies, so turn it on only for a collector you are content to send that to.
Locally, export the same variables before `uv run action/agent.py run`.

**Every report stays in the artifact.** Each run's `agent-report` artifact
has a `history/` folder with every earlier report on the pull request since
its first audit comment, numbered in run order with its commit, so the
newest download holds the whole trail. The agent gets only a short digest
of them, at most 60 lines: per earlier run, its commit and each finding's
severity, title and page, and what it judged fixed. The full reports stay
in the artifact.

The comment is short: a count, one bullet per finding at or above
`min_severity` (title, where, and one sentence), the pages that still hold,
and a folded block with each fix and its evidence. It says how many findings below
`min_severity` it left out. Each later run posts a new comment, at the
bottom of the thread where GitHub notifies people, and hides the previous
audit comment as outdated, so earlier reports stay folded on the pull
request. When a run finds nothing at that severity but an earlier comment
exists, the new comment shows the counts and what was fixed. A run that
fails or is skipped makes no report, so it posts nothing and leaves the last
comment visible, which may then be out of date. To title the comment
differently, set `title` under the publish step's `with:`.

Each run on a pull request that changes a file a page names costs one model
run; a run on one that changes none calls no model.

`uv run --no-config --script action/agent.py run --help` lists every option
the agent takes, with its default, and `publish --help` the publish options.

This repository's own `.github/workflows/knowledge-audit.yml` runs the same
commands as separate steps instead of `uses:`: in the previous job,
`action/agent.py previous --pr N --resolve SHA` and the upload of the
previous report; in the audit job, `action/agent.py run --base origin/BASE
--head HEAD` and the upload of the report; in the publish job, the download
and `action/agent.py publish REPORT --pr N`. Read
it to see exactly what the audit runs.

**Ollama.** Ollama Cloud, as in the example, needs only the API key: its
OpenAI-compatible endpoint is `https://ollama.com/v1`, and the model name has
no `:cloud` suffix. For a server of your own, set the model's context size
high enough for the audit, with `PARAMETER num_ctx 65536` in a Modelfile or
`OLLAMA_CONTEXT_LENGTH=65536` for the server. Ollama serves a smaller context
than the model reports unless you set it, so a long conversation is cut
without warning. A GitHub-hosted runner cannot reach Ollama on your own
machine; use a self-hosted runner or a URL the runner can reach.

Audit mode runs on a `workflow_dispatch` or an `issue_comment` that passes
the `base` input, as the example does, or on a `pull_request` from the same
repository. Never use `pull_request_target`: it runs
with your secrets for a fork's pull request too. On any other event,
`schedule` included, the action stops with:

```
kmctl audit: refused for event 'pull_request_target'; audit mode runs on a pull_request from the same repository, a workflow_dispatch or an issue_comment.
```

Keep `persist-credentials: false` on the checkout, and do not set `GH_TOKEN`
or `GITHUB_TOKEN` for the job. The agent has no shell, but `read_file`
reaches `.git/config`, so it refuses to start when either variable is set or
git config holds checkout's token. Run locally with `GH_TOKEN` set, it prints
this and exits 2:

```
agent: refused: GH_TOKEN is set, and the agent could read the token. Give it only to the publish job, which runs no agent.
```

The audit job, which runs the agent, holds no token. The previous job gets
a token with `pull-requests: read` and `actions: read`, and the publish job
one with `pull-requests: write` and `statuses: write`; neither runs the
agent. Keep the three jobs apart: on a self-hosted runner that reuses its
machine between jobs, the agent could leave behind code that a later job
then runs with its token.

The API key reaches the model provider, never the agent's tools. Still use
a key made for the audit, with a spending limit.

The agent reads your repository's files, so anything checked into it,
secrets included, is in its view, as are lines the pull request removes
from the files it checks, and its findings quote what it read into
the pull request comment.

`pull-requests: write` lets the publish job post its comment and hide the previous one.
When the audit fails or is skipped, publish finds no report, posts nothing
and passes, and the last comment stays as it was.

### 6. Later: upgrade to a newer release

Once kmctl has releases, the repository's Releases page lists each one with
its `vX.Y.Z` tag. To move to a newer one:

1. Install kmctl at the new tag, replacing `vX.Y.Z` with it:

   ```
   uv tool install --force git+https://github.com/JasperHG90/kmctl@vX.Y.Z#subdirectory=packages/kmctl
   ```

   `--force` replaces the kmctl you have. `kmctl --version` then prints the
   new version, except in a repository whose `apm.lock.yaml` still pins the
   old one: there it prints the pinned version, followed by
   `(pinned by apm.lock.yaml; kmctl X.Y.Z is on PATH)`, until step 2 moves
   the pin.

2. In each repository where you installed kmctl's package, set `ref` in
   kmctl's `apm.yml` entry to the same tag (moving from v0.12.2 or older to
   a later release, also change `path: apm` to `path: packages/kmctl/apm`),
   then run the `apm install` line
   you installed with and `kmctl init` again, for example:

   ```
   uvx --from apm-cli==0.39.3 apm install --target claude
   kmctl init
   ```

   An install made with APM 0.33.0 (kmctl v0.18 or older) needs a one-time
   switch first: [Upgrade from v0.18 to v1.0](upgrade-from-v0-18-to-v1-0.md).

   For a user-scope install, change `~/.apm/apm.yml` and run
   `apm install -g`.
   `kmctl doctor` then reports `claude.lock` (and `antigravity.lock`) as
   `ok` at the new version.

3. Change the ref in each workflow's `uses: JasperHG90/kmctl@`
   line to the same tag.

### 7. To remove kmctl

From the repository root:

```
uvx --from apm-cli==0.39.3 apm uninstall github.com/JasperHG90/kmctl/packages/kmctl/apm
```

`apm uninstall` takes kmctl's entry out of `apm.yml` and removes the
package for every harness: the skills, agents, rules, hooks and both MCP
servers. The name is the host, owner and repository of the entry's `git:`
URL, then its `path`: `packages/kmctl/apm`, or `apm` for a release at
v0.12.2 or older.

For a user-scope install, run `apm uninstall -g` with the same name, then
remove okf's MCP server, which APM leaves in your user `.claude.json`:

```
claude mcp remove bundle --scope user
```

Run `kmctl doctor` afterwards to see what is left.

## Check it worked

In the repository, run:

```
kmctl doctor
```

It checks the tools kmctl needs, the `kmctl init` files and, for each
harness installed, the APM lock, every file the lock lists, the hook,
okf's skills and MCP server, kmctl's MCP server, for Claude Code okf's two
agents, and for Antigravity that no okf Stop handler from APM 0.33.0 is
left and the folder's trust. It writes nothing
and uses no network. After both installs, on a machine without the
`claude` and `agy` CLIs, it printed, and exited 0:

```
ok   kmctl.version: kmctl 1.0.0
ok   dep.uv: …/bin/uv
ok   dep.git: /usr/bin/git
ok   dep.apm: APM runs from uv's cache: Agent Package Manager (APM) CLI version 0.39.3
warn dep.claude: claude is not on PATH (needed only by someone who uses claude, which is installed here); install Claude Code (https://code.claude.com/docs/en/setup)
warn dep.agy: agy is not on PATH (needed only by someone who uses antigravity, which is installed here); install the Antigravity CLI so agy is on PATH
ok   init.okf: .okf/index.md exists
ok   init.docs: docs/README.md exists
ok   kmctl.harness: installed for claude, antigravity
ok   claude.lock: apm.lock.yaml has kmctl's package at v1.0.0
ok   claude.files: 49 kmctl paths match apm.lock.yaml
ok   claude.okf-skills: 22 okf skill paths match apm.lock.yaml
ok   claude.hook: .claude/settings.json runs kmctl's SessionStart hook script
ok   claude.okf-agents: okf's agents bundle-weaver, event-analyzer are there
ok   claude.okf-mcp: .mcp.json declares okf's MCP server bundle
ok   claude.kmctl-mcp: .mcp.json runs kmctl mcp at v1.0.0
ok   antigravity.lock: apm.lock.yaml has kmctl's package at v1.0.0
ok   antigravity.files: 47 kmctl paths match apm.lock.yaml
ok   antigravity.okf-skills: 22 okf skill paths match apm.lock.yaml
ok   antigravity.hook: .agents/hooks.json runs kmctl's SessionStart hook script
ok   antigravity.okf-stop: .agents/hooks.json runs no okf Stop check
ok   antigravity.okf-mcp: .agents/mcp_config.json declares okf's MCP server bundle
ok   antigravity.kmctl-mcp: .agents/mcp_config.json runs kmctl mcp at v1.0.0
```

Before the install, the same command printed, and exited 1:

```
ok   kmctl.version: kmctl 1.0.0
ok   dep.uv: …/bin/uv
ok   dep.git: /usr/bin/git
fail dep.apm: APM 0.39.3 is not in uv's cache; run uvx --from apm-cli==0.39.3 apm --version, which downloads it once
fail init.okf: .okf/index.md is missing; run kmctl init
fail init.docs: docs/README.md is missing; run kmctl init
fail kmctl.harness: no kmctl harness in this repository; run apm install --target claude (kmctl's package must be in apm.yml)
```

Each `fail` line names what is wrong and, after the `;`, the command that
fixes it. With one skill file deleted, it printed
`fail claude.files: .claude/skills/write-docs/SKILL.md is missing; run apm install --target claude (kmctl's package must be in apm.yml)`.
A `warn` line has the same shape but fails nothing, so doctor still exits 0.
It is for what doctor cannot judge from here. Without `agy` on PATH, for
example, it prints
`warn dep.agy: agy is not on PATH (needed only by someone who uses antigravity, which is installed here); install the Antigravity CLI so agy is on PATH`:
the harnesses installed are shared by everyone on the repository, so only
someone who uses Antigravity needs `agy`. `antigravity.trust` warns the same
way, because doctor reads only the agy CLI's trusted folders and does not
check trust given in the Antigravity IDE.
For an install made with `apm install -g`, run `kmctl doctor --scope user`.
After you upgrade kmctl, `claude.lock` fails until you move the `apm.yml`
ref to the new tag, as in step 6.

For the action, open a pull request: the `knowledge` job runs and its summary
shows the `kmctl check` report. For the audit, open a
pull request that changes a file a page names in its `sources`, and mark
it ready for review: the pending workflow marks its `audit` status pending
and the audit starts. Comment `/audit` to run it again; the Actions form,
through the status's Details link, is the fallback. When it finishes,
`audit` turns green and, when it has a finding, a comment appears on the
pull request.

All options of these commands are in [Commands](../reference/commands.md).
Why kmctl has one hook and the audit only reports is in
[Why one hook and report-only audits](../explanation/why-one-hook-and-report-only-audits.md).
