---
description: "The shape of a decision record, its length caps and which records kmctl check holds to them."
stale_after: 2027-02-28
sources:
  - packages/kmctl/src/kmctl/kinds.py
  - packages/kmctl/src/kmctl/checks.py
---

# Decision records

## Summary

A decision record in `.okf/decisions/` has a fixed, short shape.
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
| `description` | One short sentence. |
| `## Context` | At most three sentences: the problem and what forced a choice. |
| `## Decision` | One sentence, "We chose X over Y because Z.", then, when other options were rejected too, one line: "Also rejected: A, because ...; B, because ...", with a short reason for each. |
| `## Consequences` | At most three bullets: what changes for the team. |
| `## Supersedes` | Optional. The records this one replaces, or a part of one (`- The <part> of [ADR N](file): <reason>.`), each with a link and a reason. A record replaced whole is deprecated; one replaced in part keeps its status. The supersede tool writes it; nobody types it by hand. |
| `## Corrections` | Optional, and last. One dated line per stale fact in an accepted record: `- YYYY-MM-DD: <fact>.` |

The sections come in that order. Detail that does not fit goes in a linked
prototype or the pull request.

An older record may end in dated `## Correction, YYYY-MM-DD` sections
instead of one `## Corrections` section. They still pass `kmctl check`, and
nobody needs to rewrite them.

### Plain language

The comment at the top of a new record, and kmctl's `okf-bundle` rule, say
the same thing:

> Write for a teammate who has 30 seconds. Use short words and the active
> voice. Use a plain word where one works, not jargon. Do not hedge. Put one
> idea in each sentence.

### Length caps

`kmctl check` reports each one as check `decision-length`.

| What | Warning over | Warning naming the higher cap over |
|---|---|---|
| Body | 200 words | 400 words |
| `description` | 25 words | 40 words |

Both are warnings: they print but pass, unless you give `--strict`. The
GitHub Action never passes `--strict`, so length never fails a pull request.
Each finding names the count, the cap and the fix.

What counts in the body:

- Words outside the front matter, the `#` title included, split on spaces.
- The "Also rejected" line, and any other section before `## Supersedes`,
  such as an `## Amended` section in an older record.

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

### Filled in before it is accepted

A record is not filled in when:

- a `## Context`, `## Decision` or `## Consequences` section it has holds
  only blank lines and HTML comments, as the `new` tool leaves it. A record
  without one of these sections is not caught by this;
- a line of its body holds `TODO`, `TBD` or `FIXME` as an uppercase word
  outside a code span or a fenced code block. A lowercase `todo`, such as
  the `todo` verb of an audit command, does not count.

No route accepts such a record: `kmctl accept`, the MCP `accept` tool and
the CI action's Commit suggestion each refuse it and name each empty section
and each line with a TODO. `kmctl check` reports each one as an error, check
`decision-unfilled`, for a record that is a draft or that is new, as the
length caps count new. An accepted record that is not new is never checked,
so old text never fails an upgrade.
