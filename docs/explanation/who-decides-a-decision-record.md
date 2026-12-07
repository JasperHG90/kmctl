---
description: "Why the author of a pull request accepts each draft decision, in their coding agent's dialog or by Commit suggestion, and CI only blocks a draft at review."
stale_after: 2027-02-23
sources:
  - resource: "packages/kmctl/src/kmctl/accept.py"
  - resource: "packages/kmctl/src/kmctl/mcp_server.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
  - resource: "action/knowledge-ci.sh"
verified:
  - by: human:jasper
    at: 2026-11-27T20:44:03Z
---

# Who decides a decision record

## The question

In a team that builds with coding agents, the agents write most decision
records. A record says "we chose this", so somebody has to have chosen it.
Before this change, nothing said who. `kmctl check` passed a draft, no verb
accepted one, and in one repository 29 of the 44 decision records that
merged pull requests added were still drafts when they merged.

kmctl answers with one rule: the author decides, their coding agent applies,
and CI enforces.

## How it works

Two parties act. The **author** of the pull request decides. Their **coding
agent**, in the author's local session, calls every kmctl tool but one:
to accept a draft, the agent's `accept` tool asks the author in a dialog,
and only the author's **Accept** writes it. Where no dialog shows, the
agent runs `kmctl accept` only once the author has said accept in chat.
CI only checks.

| Step | Decides | Runs it | Where | How |
|---|---|---|---|---|
| Draft | Coding agent | Coding agent | Local | kmctl's `new` tool, which writes a decision as a draft by default |
| List open drafts | | Coding agent | Local | kmctl's `decisions` tool, or `kmctl check --no-drafts` |
| Accept or drop | Author | Author | Local, or GitHub once ready | kmctl's `accept` tool, which asks the author in a dialog; `kmctl accept NUMBER` in a terminal, or run by the agent once the author says accept in chat where no dialog shows; **Commit suggestion** on the comment kmctl's action posts (ADR 0072); or delete the file |
| Mark ready | Author | Author | GitHub | Ready for review |
| Block drafts | | kmctl's action | CI | `kmctl check --no-drafts --base origin/<base>`: only the drafts the pull request adds, and the records it adds with another status but no `verified` entry naming a person |
| Review and merge | Reviewer | Reviewer | GitHub | Normal code review |

A record's status moves like this. Each box is a status; the coding agent
creates every draft. Nobody sets `status` by hand: a record a pull
request adds as `stable` with no `verified` entry naming a person is
unaccepted, fails CI like a draft, and is accepted the same way, keeping
its status.

```mermaid
flowchart TD
    D[Draft] -->|PR author accepts| S[Stable]
    D -->|author drops| X[Deleted]
    S -->|a later decision replaces it| R[Superseded]
```

One pull request, from start to merge. Boxes are actions, diamonds are
questions, and each names who acts. Every agent step ends with a push,
which runs CI again.

```mermaid
flowchart TD
    A[Coding agent drafts decisions] --> C{Author: keep each draft?}
    C -->|yes, author presses Accept in the agent's dialog| F[Author marks PR ready]
    C -->|no, agent deletes it| F
    F --> G{CI: drafts left?}
    G -->|yes: author commits the suggestion on the PR, or goes back to the agent| C
    G -->|no| L[Reviewer approves, PR merges]
```

The same pull request, read top to bottom by who talks to whom:

```mermaid
sequenceDiagram
    participant A as Author
    participant G as Coding agent
    participant CI
    participant R as Reviewer
    G->>A: open drafts, one summary each
    G->>A: accept dialog for each kept draft
    A->>G: Accept, or drop
    G->>CI: push
    A->>CI: mark PR ready
    CI->>CI: kmctl check --no-drafts
    R->>CI: approve and merge
```

## Why it is this way

**A person says yes.** `stable` has to mean somebody chose it. So only a
person accepts (ADR 0068): `kmctl accept` refuses a `--by` that is
not `human:<id>`, the agent's `accept` tool writes only when the author
presses Accept in its dialog (ADR 0074) or, where no dialog shows, runs
`kmctl accept` only after the author said accept in chat, and CI never runs
it. kmctl adds no
log line for it (ADR 0066) and the commit's author may be the agent, so the
record itself keeps the name, in the `verified` entry accept writes.

**The author, not the reviewer.** The author was there when the choice was
made and can explain it. A reviewer's approval covers the whole change, not
one record, so kmctl does not count it as accepting a decision.

**Blocked at review, not before.** A draft pull request is where a draft
belongs: the work is still moving. The action's default, `fail-when-ready`,
checks only once the pull request is ready for review. Set `drafts: fail` to
check on every run.

**Accepting names the person.** Accepting answers "did we choose this?"
once, and the record keeps the answer: `kmctl accept` writes a
`verified` entry with the person's id and the time (ADR 0068). Whether a
record still holds as the code changes is a different question, which
the `review_due` tool raises when a source changed after the record's last
commit (ADR 0067). A deprecated record, one that was superseded, is never
raised.
