---
description: "The template of a decision record, its related field, its length caps and which records kmctl check holds to them."
stale_after: 2027-02-28
sources:
  - packages/kmctl/src/kmctl/kinds.py
  - packages/kmctl/src/kmctl/checks.py
  - packages/kmctl/src/kmctl/accept.py
---

# Decision records

## Summary

A decision record in `.okf/decisions/` follows a fixed template.
The `new` tool of kmctl's MCP server writes it with a comment under each
section that says what goes there, and `kmctl check` holds the records a
change adds to length caps. The `schema` tool returns the same shape for
kind `decision`. Which choices need a
record at all is in
[Decide whether a choice needs a decision record](../how-to/decide-whether-a-choice-needs-a-decision-record.md).

## Details

### Shape

| Part | What it holds |
|---|---|
| Title | The decision as a sentence, such as "Store data in SQLite". |
| Superseded-by line | Only in a record another one replaced: `> Superseded by [ADR N](file) on YYYY-MM-DD.` directly under the title, where a reader starts, and "Superseded by ADR N." at the start of its `description`, so a search result says it too. A part replaced gets `> The <part> is superseded by [ADR N](file) on YYYY-MM-DD.` instead and keeps its description. The supersede tool writes them, and `kmctl check --fix` adds them to a deprecated record that names its replacement only at its end. Adding them to an accepted record is not a rewrite. |
| `description` | One short sentence. |
| `related` | Front matter: the ADRs, proposals and prototypes the record relates to, one path from `.okf/` with a leading `/` each, such as `/decisions/0012-slug.md`. The `new` tool writes it empty. |
| `## Context` | About 100 words with its subsection: the problem and what forced a choice. |
| `### Who this affects` | Under Context: the people and teams who build, run or use what changes. |
| `## Decision` | About 150 words, in this order: what we decided, why we decided it, and why we prefer it over the alternatives, one or two sentences each, naming each rejected option. Then each requirement as its own bullet. |
| `## Consequences` | About 200 words in three subsections: `### What becomes easier`, `### What becomes harder` and `### Risks we accept`, a few bullets each. |
| `## Revisit when` | One to three bullets, about 50 words: what would make the team reopen the choice, such as a limit reached or an assumption that stopped holding. |
| `## Supersedes` | Optional. The records this one replaces, or a part of one (`- The <part> of [ADR N](file): <reason>.`), each with a link and a reason. A record replaced whole is deprecated; one replaced in part keeps its status. The supersede tool writes it; nobody types it by hand. |
| `## Corrections` | Optional, and last. One dated line per stale fact in an accepted record: `- YYYY-MM-DD: <fact>.` |

The sections come in that order. Detail that does not fit goes in a linked
prototype or the pull request.

Records written before this template have Context, Decision and
Consequences only, with plain bullets under Consequences. They still pass
`kmctl check`, and nobody needs to rewrite them. An older record may also
end in dated `## Correction, YYYY-MM-DD` sections instead of one
`## Corrections` section; those pass too. An older deprecated record may
name its replacement only in a `Superseded by [ADR N](file)` line or a dated
`superseded by` line near its end; `kmctl check --fix` adds the line under
its title and the description prefix, and keeps the old line.

In `.okf/decisions/index.md`, `kmctl check --fix` lists the live records
first and the deprecated ones under a `## Superseded` heading after them.

### Requirement levels

The Decision section writes each requirement with an
[RFC 2119](https://www.rfc-editor.org/info/rfc2119/) key word in bold
capitals: **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT** or **MAY**. As
[RFC 8174](https://www.rfc-editor.org/info/rfc8174/) says, the words carry
that meaning only in capitals; use other words, such as "can", where you
mean no requirement.

### The `related` field

`related` is a kmctl extension field, not part of OKF v0.2
([ADR 0083](../../.okf/decisions/0083-decision-records-follow-a-template-with-revisit-when-rfc-2119-key-words-and-a-related-field.md)).
`kmctl check` fails an entry without a leading `/` or one that names no file
or folder under `.okf/` (check `related`). The `mv` tool rewrites an entry
that points at the concept it moves. okf's own graph tools build edges from
body links and `sources` only, so they do not show `related`.

### Plain language

The comment at the top of a new record, and kmctl's `okf-bundle` rule, say
the same thing:

> Write for a teammate who has a few minutes. Use short words and the
> active voice. Use a plain word where one works, not jargon. Do not hedge.
> Put one idea in each sentence.

### Length caps

`kmctl check` reports each one as check `decision-length`.

| What | Warning over | Warning naming the higher cap over |
|---|---|---|
| Body | 500 words | 700 words |
| `description` | 25 words | 40 words |

500 words is a target, not a limit: write as short as the decision allows.
Both are warnings: they print but pass, unless you give `--strict`. The
GitHub Action never passes `--strict`, so length never fails a pull request.
Each finding names the count, the cap and the fix.

What counts in the body:

- Words outside the front matter, the `#` title included, split on spaces.
- Every section and subsection before `## Supersedes`, and any other
  section there, such as an `## Amended` section in an older record.

What does not count:

- `## Supersedes`, `## Corrections` and older `## Correction` sections, and
  everything after the first of them.
- HTML comments, so the comments the `new` tool writes count for nothing
  until you replace them.

### Which records are checked

The caps check new records only. An edit to a record that already exists is
never checked, however long the record is: accepting it, superseding it,
adding a correction or changing its body or `description` brings no
finding.

| Run | A record is new when |
|---|---|
| `kmctl check --base REF` | the branch added its file since it split from REF (`git merge-base HEAD REF`). A rename is not an add. |
| `kmctl check` in a git repository | it is untracked, or staged as a new file and not yet committed (added since HEAD). |
| `kmctl check` outside git | always. |

kmctl's CI action passes `--base origin/BASE` on every pull request, so only
the records the pull request adds are checked. On a push it passes no
`--base`, and a record that is already committed is not new. The pre-commit
hook runs without `--base`, so a new record is checked at its first commit.
When git finds no commit where HEAD split from `--base`, `kmctl check` exits
2 with the `git fetch` that fixes it, rather than checking every record.

### Draft until a person accepts it

The `new` tool writes a decision with `status: draft`; `draft: false` writes
it `stable`, only for a choice its author has already accepted. `kmctl init`
writes its first decision, `0001`, as a draft too. A record is accepted when
a `verified` entry has `by: human:<id>`, which `kmctl accept`, the MCP
`accept` tool and the CI action's Commit suggestion all write. Accepting
makes a draft `stable`, keeps any other status, and removes every HTML
comment outside code, such as the writing tips the `new` tool leaves.

A written record holds no HTML comments. `kmctl check` fails a record a
change adds that is not a draft and still holds one outside its front
matter, a code span or a fenced code block (check `decision-comment`),
naming its line. A draft keeps the tips until it is accepted, and a record
already merged is never checked. When a draft already on the base branch
has comments on lines the pull request does not change, the CI action
cannot suggest removing them, so it posts a comment that names
`kmctl accept N` instead of a Commit suggestion.

A record a change adds that is not a draft but has no `verified` entry
naming a person is unaccepted: nobody chose it. `kmctl check --no-drafts`
fails it (check `unaccepted`) as it fails a draft (check `draft`), and the
CI action posts the same Commit suggestion for it. Never set `status` by
hand. A rename is not an add, so a record already in the repository is
never judged unaccepted.

### Filled in before it is accepted

A record is not filled in when:

- a `## Context`, `## Decision`, `## Consequences` or `## Revisit when`
  section it has holds only blank lines and HTML comments, as the `new`
  tool leaves it. Each template subsection it has must hold more than
  comments too: Who this affects under Context, and What becomes easier,
  What becomes harder and Risks we accept under Consequences. A
  `## Consequences` with subsections is judged by them alone. A record without one
  of these sections is not caught by this, so older records pass;
- a line of its body holds `TODO`, `TBD` or `FIXME` as an uppercase word
  outside a code span or a fenced code block. A lowercase `todo`, such as
  the `todo` verb of an audit command, does not count.

No route accepts such a record: `kmctl accept`, the MCP `accept` tool and
the CI action's Commit suggestion each refuse it and name each empty section
and each line with a TODO. `kmctl check` reports each one as an error, check
`decision-unfilled`, for a record that is a draft or that is new, as the
length caps count new. An accepted record that is not new is never checked,
so old text never fails an upgrade.
