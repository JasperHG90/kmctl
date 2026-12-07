---
paths: [".okf/**"]
---

# Using the OKF bundle

`.okf/` at the repository root holds durable knowledge as markdown with YAML
front matter (OKF v0.2). What belongs in it, and what belongs in `docs/`
instead, is `.claude/rules/docs-layout.md`.

`.loop/` is a second OKF bundle that holds this repository's ticket state. It
is written by `loopctl`, the tool this repository's tickets run on, and is
never edited by hand. This rule governs `.okf/`.

## Sections

Each section is created with its first concept.

- `summary.md`: the first page to read, at most 500 words, which
  `kmctl init` writes.
- `manifesto.md`: the root concept, the current kmctl design. Invariants in
  it follow `.claude/rules/manifesto-invariants.md`.
- `.okf/decisions/`: one record per decision where a real alternative was
  rejected, numbered `NNNN-kebab-summary.md`.
- `.okf/practices/`: lessons learned the hard way, each backed by a count or a
  code site.
- `.okf/proposals/`: designs not yet built.
- `.okf/architecture/`: the design as diagrams and implementation design, kept
  current by `.claude/rules/diagrams-stay-current.md`.
- `.okf/prototypes/`: throwaway spikes that measure an idea before it becomes a
  ticket, each a folder with a `README.md` concept, its scripts and its raw
  results.

## Start at the summary

`.okf/summary.md` is the entry point: in at most 500 words it distils what
the knowledge says as a whole, citing concepts inline as evidence, rather
than giving one bullet per decision; the indexes list the concepts.
`.okf/index.md` carries
`okf_version` and links the summary, the manifesto and each section. Each
section has its own `index.md` listing its concepts with the description
from each concept's front matter. Follow links from the summary and the
indexes rather than grepping the bundle. A bundle with no summary yet
starts at `.okf/index.md`; `kmctl init` writes one. kmctl neither writes
nor checks concept counts.

`index.md` and `log.md` are reserved names. Never use either for a concept.

## Tools

Search and read knowledge with okf's MCP tools: `search_concepts`,
`read_concept` and `get_neighbors`. Find the open decisions with kmctl's
`decisions` tool and `status: draft`; it names how to accept each one.
Write with kmctl's MCP tools: `new`, `check`, `mv` and `supersede`. Where
kmctl's MCP server is not running, the same verbs run as `kmctl` commands.

## One concept is one file

A concept's path minus `.md` is its id. Filenames are kebab-case and name an
entity, never a change. Prefer updating a concept to creating a neighbor.

Every non-reserved `.md` file needs parseable front matter with a non-empty
`type`. Hand-written concepts also carry `title`, `description`, `tags` and
`generated`. Quote a `description` that holds a colon. kmctl writes only the
fields the spec defines plus the extension fields an ADR names (ADR 0080).

## Trust

An agent records itself in `generated.by` as `<producer>/<version>` (for
example `claude-opus/5.5`). A `verified` entry with `by: human:<id>` is
written when a person accepts a decision with `kmctl accept`, not
by a check of each page.

kmctl's `review_due` tool lists a page whose source changed after the page's
own last commit, or whose `stale_after` passed. Before review, the same tool
with `base` set to `origin/main` lists the pages the branch made due.
Bring each one up to date and commit the edit, which takes it off the list.

## Writing back

Touching a concept means updating its body. A change needs no line in
`log.md`.

When a change makes `.okf/summary.md` wrong, update it in the same change.
The summary is best-effort: nothing checks that it is current, so no check
warns or fails when a concept changes and the summary does not.

<constraint name="kmctl-writes-no-log">
WHY: every line appended to the end of `log.md` lands in the same place, so
two open pull requests that both append one conflict there. In a repository
that used kmctl, a third of the commits touched the log, and git history
already records each of those changes.

No kmctl verb adds a line to `log.md`, and `kmctl init` creates no log.
Git history is the record of what changed and when, and a decision's
`verified` front matter records who accepted it. A repository may still keep
a log by hand, so an existing `log.md` is left alone: never rewrite or delete
it, and never use the name for a concept.
</constraint>

## Decisions

When a choice meets this bar, write its draft record in the same change, without being asked:
A decision record is written when a choice changes how the team builds
software (process, architecture, conventions, the toolchain), even when a
file in the change holds it, unless a check (a test or a lint that fails
when someone breaks the choice) already enforces it. A product feature is
not a decision by itself, and neither is a detail inside a choice already
recorded: "we use prek" needs a record; "we add a pytest hook to prek" does
not. Procedure goes into a skill, and a code-level rule (such as "use arrow
functions") into a lint.

A decision gets its record at the moment it is made, in the same change that
acts on it. The record carries Context with Who this affects, Decision (with the rejected
alternatives), Consequences and Revisit when, then, only when needed,
`## Supersedes` and `## Corrections`, in that order. Its front matter's
`related` lists the ADRs, proposals and prototypes it relates to, each a
path from `.okf/` with a leading `/`, such as `/decisions/0012-slug.md`;
`kmctl check` fails one that does not exist. `status` is `draft`, `stable` or
`deprecated`. A `draft` record holds a choice written down but not yet
accepted; a proposal in `proposals/` weighs options before there is a
choice. `kmctl accept` makes a draft `stable` and adds a
`verified` entry naming the person.

<constraint name="accepted-records-keep-their-text">
WHY: in a repository that used kmctl, 35 of 61 records collected 97
Correction sections, most of them detail moving (a path, a count, a pinned
SHA) rather than a choice proven wrong, and 62 of 63 records were edited
after their first commit. A record rewritten to fit a pull request no longer
says what was decided at the time.

Once a record is accepted, its existing text is never rewritten. A stale
fact (a path, a count, a SHA) gets a dated line under `## Corrections`,
`- YYYY-MM-DD: <fact>.`, one line per stale fact, naming the fact and its
new value (the section is the record's last, and a record that has none
gets one), and a changed decision gets a superseding record: write the new one with
kmctl's `new` tool, then call its `supersede` tool with the reason, which
deprecates the old record and links the two. It writes
`> Superseded by [ADR N](file) on YYYY-MM-DD.` directly under the old
record's title, where a reader starts, and starts its `description` with
"Superseded by ADR N."; `kmctl check --fix` adds both to a deprecated record
that names its replacement only at its end. These marks add a line or edit
front matter, so they are not a rewrite. `kmctl check --base
origin/main` warns when a branch changes an accepted record's existing
lines.
</constraint>

<constraint name="records-follow-the-template">
WHY: records cut to 200 words lost context a later reader needed, and
requirements written in loose words could not be told from suggestions.

Write for a teammate who has a few minutes. Use short words and the active
voice. Use a plain word where one works, not jargon. Do not hedge. Put one
idea in each sentence.

The title is the decision as a sentence. Context, about 100 words, says
the problem and what forced a choice, and its `### Who this affects` names
the people and teams who build, run or use what changes. Decision, about
150 words, says what we decided, why, and why we prefer it over the
alternatives, one or two sentences each, then each requirement as its own
bullet. Consequences, about 200 words, holds three subsections:
`### What becomes easier`, `### What becomes harder` and
`### Risks we accept`. Revisit when holds one to three bullets, about 50
words, on what would make the team reopen the choice. Detail goes in a
linked prototype or the pull request.

Write each requirement with an RFC 2119 key word in bold capitals: **MUST**,
**MUST NOT**, **SHOULD**, **SHOULD NOT** or **MAY**. As RFC 8174 says, the
words carry that meaning only in capitals; use other words, such as can,
where you mean no requirement.

Aim for 500 words in the body, a target and not a limit, and keep it as short
as the decision allows; `## Supersedes` and `## Corrections` do not count.
`kmctl check` warns when a record a change adds has a body over 500 words or
a `description` over 25, and again over 700 or 40,
failing only with `--strict`; an edit to an existing record is never checked.
</constraint>

<constraint name="drafts-are-settled-before-review">
WHY: in a repository that used kmctl, 29 of the 44 decision records that
merged pull requests added were still drafts when they merged, so nobody had
said yes to them.

Write a decision you record for a person as a draft: kmctl's `new` tool
writes a decision as one unless told `draft: false`. You may push a draft
and open the pull request: kmctl's CI action fails only once the pull
request is ready for review with a draft it adds still in it, and it posts
a Commit suggestion on each one that accepts it. Never set `status` by
hand: `kmctl check --no-drafts` also fails a record the change adds whose
`verified` names no person, whatever its status says.

Before the pull request is marked ready for review, list the drafts it
adds with kmctl's `decisions` tool with `status` set to `draft`, or
`kmctl check --no-drafts --base origin/main`, and explain each one to its
author in a sentence or two. The author says accept, change or drop. To
accept, call kmctl's `accept` tool: it asks the author in a dialog and
writes only when they press Accept. Where no dialog shows (a client
without elicitation, such as Antigravity or Claude Code in VS Code, or a
cancelled dialog), run `kmctl accept <number>` yourself, but only once
the author has said accept in chat, or leave it to them to click Commit
suggestion on the pull request. To drop one, delete its file and its line
in `.okf/decisions/index.md`. Never accept a draft the author did not say
yes to.
</constraint>

<constraint name="okf-changes-are-validated">
WHY: a malformed concept still renders and still reads as knowledge.

A change to `.okf/` is not done until okf's `validate` skill passes against
it with `--strict`.
</constraint>

<constraint name="okf-indexes-track-their-directory">
WHY: a reader who trusts an index stops looking when it is wrong.

Adding, renaming or removing a concept updates that section's `index.md` in
the same change: `kmctl check --fix` writes it from the front matter of the
concepts in its folder. After a merge, a conflict in a section index is fixed
by running `kmctl check --fix` again, not by hand. A new section adds its link
to the root index. Rename a concept with kmctl's `mv` tool, which also
rewrites the links to it. When `kmctl check` reports two decisions with one
number, or `kmctl check --base origin/main` reports a number the base already
took, make the `mv` call it names.
</constraint>
