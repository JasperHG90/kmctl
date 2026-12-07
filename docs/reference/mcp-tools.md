---
description: "Every tool kmctl mcp serves, its inputs and what it returns."
stale_after: 2027-02-28
sources:
  - resource: "packages/kmctl/src/kmctl/mcp_server.py"
  - resource: "packages/kmctl/src/kmctl/decisions.py"
---

# MCP tools

## Summary

`kmctl mcp` is a stdio MCP server. Claude Code and Antigravity start it from
the entry kmctl's APM package declares, `uvx --from` kmctl's git URL at the
package's release tag, then `kmctl mcp`; `kmctl doctor` checks that entry.
This server is how an agent works with kmctl: the CLI keeps only the verbs
people and scripts run (`init`, `check`, `briefing`, `accept`,
`doctor` and `mcp`, in the [commands reference](commands.md)). Each tool
calls a function of kmctl's library and returns JSON. `check` returns an
object with `fixed`, `mentions` and the `findings` list that
`kmctl check --json` prints, and `accept` writes the bytes `kmctl accept`
writes. To search and read knowledge, use okf's MCP server
(`search_concepts`, `read_concept`, `get_neighbors`); this one does not.

Every tool but `schema` takes `path`, the repository: absolute, or relative
to the folder the server started in, from which kmctl walks up to the first
folder with `.git`. The default is the folder the server started in. An
absolute path is safest. A refused call is a tool error,
`Error executing tool TOOL: refused: REASON`, where the reason names the fix.

The server's instructions also tell an agent what to do about a decision
number clash, whether `check` reports it, kmctl's CI action comments on it,
or a person asks "Renumber this to NNNN": call `check` with `fix` and
`base`, or `mv` to the number the person names when it differs. When `check`
with `fix` and `base` has moved one record and `mv` refuses the next, the
refusal names the files the earlier moves changed.

| Tool | What it does | CLI verb for people |
|---|---|---|
| `new` | Create a `.okf/` concept or a `docs/` page with its front matter, skeleton and index entry. | none |
| `accept` | Ask the person, in a dialog, to accept a decision no person has accepted yet; it writes only when they press Accept. | `kmctl accept N` |
| `supersede` | Mark one decision superseded by another, with the reason, and link the two records both ways. | none |
| `mv` | Rename a concept and rewrite the links to it. | none |
| `check` | Check indexes, decision numbers and lengths, front matter and links; `fix` writes the indexes first, and with `base` renumbers a decision whose number the base took. | `kmctl check` |
| `review_due` | List the concepts and `docs/` pages due for review, with the reasons. | none |
| `schema` | Print one document kind's JSON Schema, or list the kinds. | none |
| `decisions` | List the decision records, and for each draft how a person accepts it. | none |
| `candidates` | List the changes since the newest decision record that may hold a decision no record covers. | none |

> [!NOTE]
> Some clients show no dialog. Claude Code in VS Code declares no
> elicitation capability, so `accept` is refused there. Antigravity declares
> it, then answers `cancel` at once, so `accept` writes nothing. In both,
> the agent runs `kmctl accept N` itself, but only once the person has said
> accept in chat; `--by` defaults to their `gh` login. Otherwise the person
> commits the suggestion kmctl's CI action posts on the pull request.

## Details

### `new`

| Input | Meaning | Default |
|---|---|---|
| `kind` | `decision`, `practice`, `proposal` or `prototype` for a `.okf/` concept; `doc` for a `docs/` page. Required. | |
| `title` | The title; its kebab-case form names the file. Required. | |
| `description` | One sentence for the front matter and the index entry. Required for a concept. | empty |
| `doc_type` | `doc` only, and required for it: `tutorial`, `how-to`, `reference` or `explanation`. | none |
| `sources` | Not for a doc: files or folders the concept describes; each must exist. | none |
| `stale_after` | Not for a doc: a duration (`30d`, `12w`, `6m`, `1y`) or a date such as `2027-01-15`. | none |
| `draft` | `decision` only: write `status: draft`. `false` writes `status: stable`, only for a decision its author has already accepted. Leave it out for any other kind. | a decision is a draft |
| `path` | The repository. | the server's folder |

A decision gets an empty `related` list in its front matter, for the paths
of the records, proposals and prototypes it relates to. Returns, for a
concept, `id`, `path` and `created_section`; for a doc, `path`,
`created_folder` and `warnings`.

### `accept`

| Input | Meaning | Default |
|---|---|---|
| `number` | The decision's number, `12` or `0012`. Required. | |
| `path` | The repository. | the server's folder |

It takes no identity: the person gives it. The tool asks through MCP
elicitation. The dialog quotes the record's title and its Decision sentence
(an older record's `description` when it has none), and its form has one
field, who accepts it, filled in with `human:` and the `gh api user` login.
It has no checkbox. Only the person's Accept writes, the bytes
`kmctl accept` writes: a `verified` entry naming them, `status: stable`
for a draft, and the body without any HTML comment outside a code span or a
fenced code block, such as the `new` tool's writing tips. A record with another status, such as `stable` written with no
person in `verified`, keeps its status. The result is JSON:

- On accept: `accepted: true`, `id`, `path`, `status` (the record's status
  now), `verified` (`by`, `at`) and a `message` naming them.
- On decline: `accepted: false` and "Nothing was written: the person
  declined decision N."
- On cancel: `accepted: false`, "Nothing was written", and, if no dialog
  showed, to run `kmctl accept N` only once the person says accept in chat,
  or else to push so they commit the suggestion on the pull request.

A client that declared no elicitation capability is refused, naming the
same two routes. A record that is missing, already has a `verified` entry
naming a person, or is not filled in (an
empty `## Context`, `## Decision`, `## Consequences` or `## Revisit when`
section or template subsection, or a `TODO`,
`TBD` or `FIXME` outside code) is refused before anything is asked, and the
refusal names what is missing.

### `supersede`

| Input | Meaning | Default |
|---|---|---|
| `old` | The number of the decision being replaced. Required. | |
| `new` | The number of the decision that replaces it; write it first with `new`. Required. | |
| `reason` | Why, as one short clause. Required; an empty one is refused. | |
| `part` | The part of the old decision replaced, when not all of it, such as `draft check`. | none |
| `path` | The repository. | the server's folder |

The new record gets `- [ADR OLD](file): <reason>.`, or
`- The <part> of [ADR OLD](file): <reason>.`, under its `## Supersedes`. The
old record gets
`status: deprecated`, `> Superseded by [ADR NEW](file) on YYYY-MM-DD.`
directly under its `#` title, and a `description` that starts with
"Superseded by ADR NEW."; its index entry moves under `## Superseded`,
where that description names the replacement. No line of its body changes, so this is
no rewrite of an accepted record. With `part`, only that part goes: the old
record keeps its status and description, and may already be deprecated, and
gets `> The <part> is superseded by [ADR NEW](file) on YYYY-MM-DD.` under
its title, below any such line already there, and adds no index marker.
`kmctl check` holds a whole-record bullet's record to `deprecated`, and a
part bullet only to a link that resolves. Returns `old` and `new`, both
concept ids.

### `mv`

| Input | Meaning | Default |
|---|---|---|
| `old` | The concept's id, such as `decisions/0008-x`. Required. | |
| `new` | Its new id, in the same folder. Required. | |
| `path` | The repository. | the server's folder |

It also rewrites a decision's `related` front matter entry that points at
the concept it moves. Returns `old`, `new`, `path`, `updated` and
`mentions`: the lines that still name the old id, to fix by hand.

### `check`

| Input | Meaning | Default |
|---|---|---|
| `fix` | First write each missing or stale docs folder index and `.okf/` section index. With `base`, first move each decision the branch added whose number the base took to the next number free on both sides, as `mv` does. | `false` |
| `no_drafts` | Also fail on each draft decision, and on each one the change adds with no `verified` entry naming a person (check `unaccepted`); with `base`, only on those the branch adds. | `false` |
| `base` | The branch this one merges into, such as `origin/main`. | none |
| `path` | The repository. | the server's folder |

Returns `fixed`, the files `fix` wrote; `mentions`, with `fix` and `base`,
each line a renumber left that still says a moved record's old number, id
or file name (`file`, `line`, `text`), without the lines the base holds as
they are, to change by hand where it means the moved record; and
`findings`, the list `kmctl check --json` prints (`check`, `file`, `line`,
`message`, `level`).
The change is done when no finding has level `error`.

### `review_due`

| Input | Meaning | Default |
|---|---|---|
| `base` | List only what the branch made due since it split from this one. | none |
| `path` | The repository. | the server's folder |

A page is due when a commit after its own last commit changed one of its
sources, or its `stale_after` passed. A concept with `status: deprecated`,
such as a superseded decision record, is never listed and gets no notice.
Returns `due` (each with `id`, `path`
and `reasons`), `notices` and `history_skipped`. Treat
each page as a lead to check, not a fact.

### `schema`

| Input | Meaning | Default |
|---|---|---|
| `kind` | A document kind, such as `decision`. | none: the list of kinds |

Returns the kind's JSON Schema, or with no kind an object of each kind to
where it lives and what it is for.

### `decisions`

| Input | Meaning | Default |
|---|---|---|
| `status` | Only records with this status: `draft`, `stable` or `deprecated`. `draft` lists the open ones. | every record |
| `path` | The repository. | the server's folder |

Returns a list, one entry per record by number: `number`, `id`, `path`,
`title`, `status`, `description` and `accept`. For a draft, `accept` names
the three ways a person accepts it: the `accept` tool, `kmctl accept N`
(the person runs it, or, where no dialog shows, the agent runs it once the
person says accept in chat), and Commit suggestion on the comment kmctl's CI
action posts on the pull request. For any other record it is empty.

### `candidates`

| Input | Meaning | Default |
|---|---|---|
| `since` | List the changes after this commit, tag or branch, such as `v0.13.0`. | after the commit that added the newest committed decision record, or the whole history |
| `path` | The repository. | the server's folder |

Returns a list, one object per change, highest score first: `sha`, `parent`,
`kind`, `subject`, `message`, `slug`, `plan`, `files`, `recorded` (the
decisions the change added or amended), `signals` and `score`. It splits
history into one change per ticket merge, pull request or plain commit, and
leaves out loop state, release commits, merges of main into a branch and
placeholder commits. It calls no model and writes nothing; the decision-gaps
skill judges the list. A `since` that names no commit, or a folder outside
a git repository, is refused.
