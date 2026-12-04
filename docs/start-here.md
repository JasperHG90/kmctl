---
description: "One page for people who use kmctl: install it, how your agent captures decisions and docs, and what you do at each point."
stale_after: 2027-03-01
sources:
  - resource: "packages/kmctl/src/kmctl/scaffold.py"
  - resource: "packages/kmctl/src/kmctl/accept.py"
  - resource: "packages/kmctl/src/kmctl/mcp_server.py"
  - resource: "action/agent.py"
  - resource: "action/knowledge-ci.sh"
---

# Start here

kmctl keeps your repository's knowledge next to its code. `docs/` holds
pages for people who use your project. `.okf/` holds notes for people and
agents who work on it, above all the decisions you made and why. Your
coding agent (Claude Code or Antigravity) writes almost all of it. This
page says how to set kmctl up, what the agent does on its own, and the few
things only you do.

## Install it (once per repository)

You need [uv](https://docs.astral.sh/uv/), `git` and
[APM](https://microsoft.github.io/apm) (`uv tool install apm-cli`). Pick the
latest release tag, `vX.Y.Z`, and use it everywhere below.

1. Install the CLI:
   `uv tool install git+https://github.com/JasperHG90/kmctl@vX.Y.Z#subdirectory=packages/kmctl`
2. Add kmctl's package to your `apm.yml`:

   ```yaml
   dependencies:
     apm:
       - git: https://github.com/JasperHG90/kmctl.git
         path: packages/kmctl/apm
         ref: vX.Y.Z
   ```

3. Install it from the repository root:
   `apm install --target claude` (or `antigravity`, or `claude,antigravity`),
   then `kmctl init` if you have not run it yet.
4. Start a new session. Claude Code asks once whether to use the `bundle`
   and `kmctl` servers: say yes. In Antigravity, trust the folder.
5. Run `kmctl doctor`. No line should say `fail`; a `warn` line says what
   it noticed and needs no action unless you use that harness.
6. Add the CI check: a workflow job that checks out with `fetch-depth: 0`
   and runs `uses: JasperHG90/kmctl@vX.Y.Z`, plus a `suggest` job with
   `mode: suggest` and `pull-requests: write`. The workflow's
   `pull_request` trigger must list `ready_for_review`, so both run when
   you mark a pull request ready.
   [Install the plugin and the CI action](how-to/install-the-plugin-and-the-ci-action.md)
   has both, ready to copy.

## What your agent captures on its own

You do not ask for any of this. At the start of each session kmctl tells
the agent where the notes live and what to write.

- **Decisions.** When the agent makes a choice that changes how the team
  builds software (process, architecture, conventions, the toolchain), it
  writes a short decision record in the same change: what was chosen, what
  was turned down, and why. That holds even when a file in the change holds
  the choice; only a test or lint that fails when someone breaks it makes a
  record unneeded. It writes it as a **draft**, because only you can say
  the choice is yours. A product feature gets no record, and neither does a
  detail inside a choice already recorded: "we use prek" needs one, "we add
  a pytest hook to prek" does not.
- **Docs.** When a change alters what users of your project see, the agent
  updates or adds the page in `docs/`, and names the code the page describes
  so kmctl can tell you later when that code changed.
- **The rest.** Design notes and lessons go to `.okf/`, and the
  agent keeps each folder's index up to date.

## What you do, and when

| When | You do |
|---|---|
| During a session | Nothing, unless the agent shows you a draft decision. |
| The agent shows a draft decision | Read it. Say accept, change or drop. To accept, the agent opens a dialog where your client shows one: click **Accept**. Claude Code in VS Code and Antigravity show none; there the agent runs `kmctl accept N` once you say accept in chat. Or leave it to the pull request. |
| You open a pull request as a draft | Nothing. Pushing draft decisions is fine: kmctl checks the notes' structure and stays quiet otherwise. |
| You mark the pull request ready for review | Each filled-in draft decision the pull request adds gets a comment quoting it when the diff shows its lines: read it, and click **Commit suggestion** to accept it. Otherwise the comment lists what the draft is missing, or names `kmctl accept N`. The check fails until every draft the pull request adds is accepted or deleted; so does a record it adds as `stable` with no one named in `verified`, which gets the same comment. Never set `status` by hand. Drafts already on `main` never fail your pull request. |
| You mark it ready, in a repository with the knowledge audit | Nothing. The audit starts, and comments when a page the pull request touched may no longer hold. After a push, comment `/audit` on the pull request to run it again. The Actions tab's **Run workflow** form is the fallback. |
| You merge | Nothing more. |
| Before a release, or any time | Ask your agent what is due for review, and to bring those notes up to date. Nothing reminds you. |

Two rules hold on every path:

- **Only you accept.** The agent can write a decision but never accept it
  for you: the dialog, the terminal command and the pull request suggestion
  each record your name.
- **Only a filled-in record can be accepted.** A record with an empty
  section or a `TODO` cannot be accepted by any route, and fails the check
  until someone fills it in.

## Where to go next

- [What you do and when](explanation/what-you-do-and-when.md): each step
  above in more detail, and why it is that way.
- [Decision records](reference/decision-records.md): the shape of a record
  and the checks on it.
- [MCP tools](reference/mcp-tools.md): what your agent can call.
