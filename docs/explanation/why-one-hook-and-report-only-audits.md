---
description: "Why the session briefing is the only hook and why audits only report."
verified:
  - by: human:jasper
    at: 2026-11-27T20:44:03Z
---

# Why one hook and report-only audits

## The question

kmctl exists to keep a repository's knowledge true. So why does what it
installs do so little? Its own hook prints a briefing when a session starts
and never stops anything, and its audit reports what is wrong but fixes
nothing.
This page explains why kmctl stops there.

## How it works

**The briefing.** When a Claude Code session starts, kmctl's own hook, which
APM installs from kmctl's package as a small script, `kmctl-briefing.sh`,
runs `kmctl briefing` and passes its output into the session. The briefing
says where each kind of knowledge lives (`docs/` for people who use the
project, `.okf/` for people and agents working on it), lists which handoffs
are live and the skills, and gives the one rule for reading knowledge. It
does not count what is due for review: you ask your agent for that when you
want it
([ADR 0070](../../.okf/decisions/0070-review-due-runs-on-demand-not-in-the-briefing-or-ci.md)). The rules for writing knowledge reach the agent from
its harness's rules folder (`.claude/rules/` or `.agents/rules/`), where
the install puts them.
The hook always exits 0: if kmctl is missing or fails, it prints a one-line
note and the session goes on.

Because the hook prints whatever the CLI prints, a newer kmctl changes the
briefing with no reinstall. The hook carries no copy of the briefing to drift out of date.

**The audit.** A separate agent checks the knowledge. In CI, turned on as
described in
[Install the plugin and the CI action](../how-to/install-the-plugin-and-the-ci-action.md),
an agent rereads, on each pull request, every page under `.okf/` and
`docs/` whose sources the pull request changed, and posts one comment on
the pull request saying which pages still hold and which the change may
have outdated
([ADR 0060](../../.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md)).
It has only read and search tools. It never edits `docs/` or `.okf/`, and
never marks a concept as verified. Outside CI,
[kmaudit](../../packages/kmaudit/README.md) checks what `.okf/` or `docs/`
claims against the code
([ADR 0043](../../.okf/decisions/0043-the-audit-is-its-own-library-kmaudit-served-over-mcp.md)).

**The free checks.** What a script can check, `kmctl check` checks on every
pull request: indexes agree with their folders, prototypes have a
`README.md`, links resolve. These cost nothing to run and fail the job when
they fail. CI does not list what is due for review, and never fails a
pull request for it.

## Why it is this way

**No hook can tell whether knowledge is still true.** Whether an architecture
page still matches the code is a judgment, not a rule a script can run. So
kmctl does the two things it can do well: it puts the right knowledge in front
of the agent at the start of every session, and it lets a separate agent
judge, on request.

**Why the briefing is injected, not linked.** A page that tells agents how to
manage knowledge is read only by an agent that already knows to look for it.
Native rule files work only in some harnesses, each with its own format. Every
harness that can run a command at session start can print the briefing
([ADR 0002](../../.okf/decisions/0002-briefing-and-rules-injected-by-the-cli.md)).
For Claude Code, kmctl's package also puts the knowledge rules in
`.claude/rules/` (APM installs it, [ADR 0014](../../.okf/decisions/0014-apm-is-the-only-install-route.md),
[ADR 0021](../../.okf/decisions/0021-apm-installs-kmctl-s-package-kmctl-plugin-patch-adds-the-rest.md))
and `kmctl init` writes a kmctl block into `CLAUDE.md`, because the briefing
alone left agents writing no architecture pages. The briefing now carries
only the one rule those files lack
([ADR 0011](../../.okf/decisions/0011-kmctl-init-writes-knowledge-rules-and-a-claude-md-block-for-claude-code.md)).

**Why there is only one hook.** Three more hooks were considered and rejected
([ADR 0004](../../.okf/decisions/0004-sessionstart-is-the-only-hook.md),
[ADR 0070](../../.okf/decisions/0070-review-due-runs-on-demand-not-in-the-briefing-or-ci.md)):

- a prompt after each code edit, naming the pages that describe that file;
- a reminder when a session stops, if covered code changed;
- a gate that refuses a commit until the pages describing the changed code
  are verified.

The commit gate shows the cost best. A refactor changes code without making
any page wrong, so the gate would refuse often for nothing, and people learn
to work around a gate like that. kmctl adds a hook or a gate
only when a count shows it catches something.

A fourth hook shipped for a while and was dropped: after each tool call, it
told the agent when a concept in `.okf/` had changed after `.okf/summary.md`.
The summary distils what is on disk, so a later agent can bring it up to date
as well as the one that changed a concept, and the CLAUDE.md block already
asks the agent to keep it right; since ADR 0069 nothing checks that it is
current at all. The hook made
every tool call wait for kmctl to start
([ADR 0029](../../.okf/decisions/0029-the-session-briefing-is-kmctl-s-only-hook-again.md)).

No Stop hook ships, not even okf's. okf's own package has an opt-in check
that can send the agent back to work at the end of a turn while a bundle's
`.okf/index.md` sets `upkeep: enforced`. kmctl installs okf's skills, not
its whole package, so that check does not come along in either harness
([ADR 0075](../../.okf/decisions/0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md),
[ADR 0079](../../.okf/decisions/0079-kmctl-installs-with-apm-install-then-kmctl-init.md)).

**Why the audit only reports.** An agent that both judges the knowledge and
edits it can quietly make the knowledge agree with itself. Keeping the audit
read-only means every change still passes a person, or an agent the person
asked
([ADR 0005](../../.okf/decisions/0005-audits-report-only.md)). The rejected
alternative was letting the audit write `verified` stamps on concepts that
pass; that would make a model's opinion look like a person's check.

**Why the audit is opt-in in CI.** The checks mode costs nothing, so it runs
on every pull request. Audit mode sends the repository to a model with your
API key, so it runs only when you add it, and only on a pull request from
the same repository
([ADR 0057](../../.okf/decisions/0057-the-audit-runs-on-a-pull-request-and-comments-on-the-decisions-it-may-have-outdated.md),
[ADR 0060](../../.okf/decisions/0060-the-ci-agent-only-rereads-the-pages-a-pull-request-changed.md)).
A fork's pull request gets no secrets, so it gets no audit. When no page
names a file the pull request changed, the agent calls no model. The agent
has no shell, so text in the pull request cannot make it read the key, and
its prompt ships inside the action, so a pull request cannot quietly loosen
the audit that checks it. A same-repository author could still change the
workflow itself; review and branch protection guard against that. The audit
runs on the pull request, not on a schedule, because a scheduled report
arrives after the change has merged, when the author who could fix the page
has moved on. To see what is due at any other time, ask your agent to call
kmctl's `review_due` tool, or audit a folder with kmaudit.

**The limits.** Nothing here forces knowledge to stay true. An agent can read
the briefing and still forget to update a decision; a pull request can pass
`kmctl check` with a stale architecture page; an audit can miss drift or
report drift that is not there. kmctl makes stale knowledge visible and
cheap to find. A person still decides what to fix.

For the commands themselves, see [Commands](../reference/commands.md).
