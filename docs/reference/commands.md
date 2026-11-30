---
description: "Every kmctl command, subcommand and option."
verified:
  - by: human:jasper
    at: 2026-11-27T20:44:03Z
---

# Commands

## Summary

Every `kmctl` command, subcommand and option, taken from
`kmctl --help` and each command's `--help`. Every command takes `--help` (or
`-h`). Commands that read or write a repository take `--path` (default: the
current directory, which must be an existing folder). `--json` prints one
machine-readable result on stdout, for scripts; without it, output is meant
for people. Warnings and refusals go to stderr.

The audit commands are not kmctl's: they belong to kmaudit, a separate
package in this repository. Its commands are in
[kmaudit commands](kmaudit-commands.md).

| Command | What it does |
|---|---|
| `kmctl init` | Create `docs/`, a starter `.okf/` bundle and a `CLAUDE.md` block; re-run to refresh the block. |
| `kmctl update` | Same as `kmctl init`. Run it after upgrading kmctl to refresh the `CLAUDE.md` block. |
| `kmctl check` | Check indexes agree with their folders, decision records carry their file's number, docs front matter has its shape, prototypes have a `README.md`, and links resolve; `--fix` writes the generated docs folder indexes and the `.okf/` section indexes first, and `--base` fails a new decision whose number the base branch took. |
| `kmctl handoffs` | List the live handoffs in `.okf/handoffs/`, newest first. |
| `kmctl briefing` | Print the session briefing: where knowledge lives, the skills, what is due, and the rule for reading knowledge. |
| `kmctl schema` | Print the JSON Schema of one document kind, or list the kinds there are. |
| `kmctl review` | Find knowledge that is due for review. Verbs: `due`. |
| `kmctl review due` | List the concepts in `.okf/` and the pages in `docs/` that are due for review, with the reason for each. |
| `kmctl verify` | Record that a person checked a concept or docs page, so `kmctl review due` drops it. |
| `kmctl summary` | Keep `.okf/summary.md`, the bundle's first page, in step with its concepts. Verbs: `ack`. |
| `kmctl summary ack` | Record that `.okf/summary.md` still holds after the concepts that changed since it. |
| `kmctl new` | Create a `.okf/` concept or a `docs/` page with its structure. Needs a repository set up by `kmctl init`. |
| `kmctl new decision` | Create a decision in `.okf/` with its front matter, skeleton, index entry and log line. |
| `kmctl new practice` | Create a practice in `.okf/`, the same way. |
| `kmctl new proposal` | Create a proposal in `.okf/`, the same way. |
| `kmctl new prototype` | Create a prototype in `.okf/`, the same way. |
| `kmctl new handoff` | Create a handoff in `.okf/`, the same way. |
| `kmctl new doc` | Create a `docs/` page in its Diataxis folder with a skeleton and its index entry. |
| `kmctl decision` | Work with decision records in `.okf/decisions/`. Verbs: `accept`, `supersede`, `candidates`. |
| `kmctl decision accept` | Accept a draft decision record: its status becomes stable, and the log names who accepted it. |
| `kmctl decision supersede` | Mark one decision superseded by another and link the two records both ways. |
| `kmctl decision candidates` | List the changes since the newest decision record that may hold an unrecorded decision. |
| `kmctl mv` | Rename a concept in `.okf/` and rewrite the links to it in `.okf/` and `docs/`. |
| `kmctl plugin` | Finish installing kmctl's APM package for an agent harness. APM (Agent Package Manager) installs the package from `apm.yml`: the skills, audit agent, knowledge rules, session hooks and okf's MCP server. Verb: `patch`. `kmctl doctor` checks the install. |
| `kmctl plugin patch` | Add what APM cannot install yet for kmctl's package; run it after `apm install`. |
| `kmctl doctor` | Check kmctl's tools, its installed package per harness and the `kmctl init` files. |

## Details

### `kmctl`

| Option | Meaning |
|---|---|
| `--version`, `-V` | Print the kmctl version and exit, as `kmctl X.Y.Z`. In a project whose `apm.lock.yaml` pins another release, it prints the pinned version, followed by `(pinned by apm.lock.yaml; kmctl X.Y.Z is on PATH)` with the version on PATH. With `KMCTL_PINNED=1` set, it prints the bare `kmctl X.Y.Z` line, for scripts. |
| `--install-completion` | Install completion for the current shell. |
| `--show-completion` | Show completion for the current shell, to copy it or customize the installation. |
| `--help`, `-h` | Show the help and exit. |

With no command, `kmctl` prints its help.

### `kmctl init`

Set a repository up. It writes:

- `docs/README.md`, the docs root index, which you write and which links
  each docs folder;
- each Diataxis folder's `README.md` index under `docs/`, generated from its
  pages, when the folder exists and the index is missing or generated and out
  of date (see `kmctl check`);
- a starter `.okf/` bundle: `index.md`, `log.md`, `manifesto.md` and
  `summary.md`, the bundle's first page, which distils what the knowledge
  says as a whole in its four sections (The project, How it works, What it
  has settled, Where it stands), with a line under each saying what goes
  there; the indexes list the concepts;
- a kmctl block between `<!-- kmctl:start -->` and `<!-- kmctl:end -->` in
  each `CLAUDE.md` and `AGENTS.md` that exists. The block lists where each
  kind of knowledge lives, says to start at `.okf/summary.md`, names the
  rules folder of each harness kmctl's package is installed for
  (`.claude/rules/` for Claude Code, `.agents/rules/` for Antigravity,
  `.opencode/rules/` for OpenCode, as `kmctl doctor` finds them), or all
  three with their tools when it finds none, and gives the
  agent six duties: record each
  choice with `kmctl new decision`, name the code a concept describes with
  `--source` and give anything time-bound a `--stale-after`, keep
  `.okf/architecture/` matching the code, give `docs/` pages their front
  matter and never edit a folder index by hand (run `kmctl check --fix`),
  update `.okf/summary.md` after adding or changing a concept (or run
  `kmctl summary ack` when it still holds), and run `kmctl check` before
  finishing. A `CLAUDE.md` that is a
  symlink to `AGENTS.md` gets one block, and stays a symlink;
- a new `CLAUDE.md` when there is none. Beside an `AGENTS.md` it holds only
  `@AGENTS.md`, because Claude Code reads `AGENTS.md` only when there is no
  `CLAUDE.md` or when `CLAUDE.md` imports it; the import loads `AGENTS.md`
  and its block once. With neither file, `CLAUDE.md` holds the block. A
  `CLAUDE.md` with an `@AGENTS.md` line, beside an `AGENTS.md`, gets no
  block;
- the decision "Keep project knowledge in an OKF bundle", with its index
  entry and log line, when `.okf/decisions/` holds no decision record: no
  `.md` file other than `index.md`, in it or in a folder inside it. Any other
  record counts, whatever its title, so a repository that records the same
  choice in its own words, or moves its decision log into `.okf/decisions/`,
  gets no copy. In a fresh bundle it is `0001`;
- a union merge for the bookkeeping files in `.gitattributes`:
  `.okf/log.md merge=union`, `.okf/index.md merge=union` and
  `.okf/*/index.md merge=union`, under a comment saying what they do. Every
  pull request that adds a concept appends to these files, so two branches
  change the same place; with the lines, `git merge` keeps both sides'
  lines instead of stopping. GitHub does not read `.gitattributes`, so a
  pull request page can still report a conflict that a local merge settles
  (ADR 0051).

It writes no rules: the four knowledge rules (`okf-bundle`, `docs-layout`,
`diagrams-stay-current` and `manifesto-invariants`) come with kmctl's skills
in kmctl's APM package, which `apm install` installs, and init never reads
or writes `.claude/rules/`.

A file that already exists is kept, so it is safe to run again, with five
exceptions. The kmctl block is added to an existing `CLAUDE.md` or
`AGENTS.md`, or replaced when it is already there, and no other text in the
file changes. Writing the first decision into a kept bundle adds its entry to
the kept indexes and a line to the kept `log.md`. Writing `summary.md` or
`manifesto.md` into a kept bundle (a bundle from an older kmctl, say) adds
the page's one entry to the kept `.okf/index.md`, where a fresh index has it
(the summary before the first entry, the manifesto after the summary), and
a line to the kept `log.md`, unless they are there already; nothing else in
either file changes, so `kmctl check` passes after it. A docs folder index kmctl
generated is rewritten when it is out of date; a hand-written one is kept. A
kept `.gitattributes` gets, after its own text, only the union lines for the
patterns it gives no `merge` attribute, so a merge driver you chose stays,
and its line endings are kept; one that is not UTF-8 is left alone with a
warning that lists the lines to add. A second run changes nothing.

A file counts as missing only when there is no directory entry for it, so a
dangling symlink counts as there. A `CLAUDE.md` or `AGENTS.md` symlink that is
dangling or points outside the repository is left alone, with a warning
naming the link and its target; init does not create or change its target.
When `AGENTS.md` is such a link and there is no `CLAUDE.md`, init writes no
`CLAUDE.md`: one with the block would hide the linked `AGENTS.md` from Claude
Code, and one importing it would load no block. Fix the link and run init
again. A symlink inside the repository is written through once.

Output lists each file as `created`, `updated` (its kmctl block, the first
decision's index entry and log line, a new page's root index entry and log
line, a generated docs folder index, or the union merge lines in
`.gitattributes`) or `kept`, then a `linked PAGE from
.okf/index.md, with a line in .okf/log.md` line for each new page it added
to a kept index, and ends with the next steps:
install kmctl's package with APM for the skills and the knowledge rules
(the install section of kmctl's README: an `apm.yml` entry, `apm install`,
`kmctl plugin patch`), fill the purpose and invariants in the manifesto (its values are the
operator's), add an architecture page once there is code, and record each
choice with `kmctl new decision`.

| Option | Meaning | Default |
|---|---|---|
| `--path DIR` | The repository to set up: an existing folder. | `.` |
| `--json` | Print one JSON object with `created`, `skipped`, `updated`, `warnings` and `linked` (the new pages it added to a kept `.okf/index.md`) lists. | off |

### `kmctl update`

The same command as `kmctl init`, with the same options and output. Run it
after upgrading kmctl: it replaces the kmctl block with this release's block,
writes each docs folder index that is missing, writes `.okf/summary.md` when
there is none and adds its entry to `.okf/index.md` and a line to
`.okf/log.md`, and keeps every other file.
It leaves your `docs/README.md` alone, so after upgrading from a kmctl that
listed every page there, `kmctl check` warns until you link each folder's
index from it. Bumping kmctl (or the CI action's ref) without running
`kmctl update` or `kmctl check --fix` fails `kmctl check` once, on each
missing folder index, with that fix in the message. To refresh the skills and the knowledge rules,
set kmctl's `ref` in `apm.yml` to the new version (and, moving past
v0.12.2, its `path` from `apm` to `packages/kmctl/apm`), run `apm install`
and then `kmctl plugin patch`.

### `kmctl check`

Check that indexes agree with their folders, that each decision record
carries its file's number, that `docs/` page front matter has its shape,
that each prototype has a `README.md`, and that links resolve.
A missing `docs/` or `.okf/` is reported as skipped, not failed.

In `docs/`:

- Each Diataxis folder (`tutorials/`, `how-to/`, `reference/`,
  `explanation/`) has a `README.md` index that kmctl generates: a marker
  line, a heading, then one entry per page with the page's `#` title and its
  `description`. A missing index, or a generated one that does not match the
  folder's pages, is an error; `kmctl check --fix` writes it. Never edit one
  by hand.
- A folder `README.md` without kmctl's marker is hand-written: kmctl leaves
  it alone, warns, and checks it lists every page in its folder.
- `docs/README.md` is yours to write. It must list each page outside the four
  folders (an error otherwise), and should link each folder's index (a
  warning otherwise).
- A page may carry front matter with the OKF fields `description`,
  `stale_after`, `verified` and `sources`. Each one present must have its OKF
  shape (check `front-matter`): `description` a string, `stale_after` a date
  or UTC timestamp, `verified` a list of `{by, at}`, `sources` a list of paths
  or `{resource}` mappings. A page with none passes.

In `.okf/`, each section's `index.md` (such as `.okf/decisions/index.md`)
must list every concept in its folder, and every entry must link a file that
exists (check `index`). `kmctl check --fix` writes each one from its folder:
the lines above its first list item (its heading) stay, without git's
conflict lines, and below them comes one entry per concept in path order, in
the form `kmctl new` writes, `- [title](file): description`, from the
concept's front matter. A deprecated decision whose body holds the
`Superseded by [ADR N](...)` line `kmctl decision supersede` writes keeps
`(superseded by ADR N)` at the end of its entry. Anything else written by
hand below the heading is dropped, so an index left with conflict lines, or
with both sides of a union merge, is fixed by one `kmctl check --fix`, and a
second run changes nothing. `.okf/index.md` is never rewritten.

In `.okf/decisions/`, a record `NNNN-slug.md` whose `title` or `#` heading
starts with `ADR` and a number must carry the file's number `NNNN`; another
number is an error (check `decision`). Two records whose file names start
with the same number are an error too, reported for each of them: two
branches that both ran `kmctl new decision` take the same number, and git
merges them without a conflict. Each finding names the exact
`kmctl mv decisions/OLD decisions/NEW` that moves that record to the next
free number, if the branch added it. With `--base REF`, the finding names
the one command that moves the record REF lacks, to the next number free in
both the working tree and REF. `--base` also catches the clash before REF is
merged in: a record whose number no record held where the branch split
from REF (`git merge-base HEAD REF`), and that REF gives to another file, is
an error, with the `kmctl mv` that fixes it. A rename that keeps the number,
on either side, is no clash. When both same-number records are new on the
branch, the finding says either one may move. kmctl's CI action passes
`--base origin/BASE` on a pull request. The entry in `decisions/index.md` that
links a record must read the record's `title`, as `kmctl new decision` writes
it, or just `ADR NNNN`; other text is an error (check `index`), as an entry
that links a missing file is. When the title starts with the wrong number,
the entry is checked against that title with `ADR NNNN` in its place, and a
wrong entry is told that corrected title.

In `.okf/`, the body of `summary.md` (outside its front matter, counted as
words between spaces) holds at most 500 words; over that is a `warning`
naming the count and the limit (check `summary`). A summary behind the
concepts that changed after it is a `warning` too (see `kmctl summary ack`),
or an `error` with `--summary-current`, which kmctl's CI action sets by
default (ADR 0056).
So is each id in a `checked.against` list in the summary's front matter
that is not a concept in the bundle. kmctl wrote that list before ADR 0048;
the next `kmctl summary ack` removes it.

With `--no-drafts`, each decision record whose `status` is `draft` is an
error (check `draft`), at the line of its `status`, with the
`kmctl decision accept` command that clears it. Without the flag, a draft
passes. kmctl's CI action sets the flag on a pull request that is ready for
review (ADR 0050).

In both, every markdown link must reach a file or folder that exists (check
`link`). A relative link resolves from the page's folder. A `/` link
resolves from the repository root in `docs/`, as GitHub renders it, and from
the bundle root in `.okf/` (OKF section 6.1). URLs, `mailto:` links, bare
`#anchor` links and links in code are skipped, and an index entry's own link
is left to the index check. A `log.md` in `.okf/` is not checked: it is
append-only, so a broken link there could never be fixed. The okf validator only warns about a missing
target inside `.okf/`; `kmctl check` fails on it (ADR 0033).

Each finding has a `level`: `error` fails the check, `warning` is printed but
does not fail it unless you pass `--strict`, and `skipped` names a part with
nothing to check.

| Option | Meaning | Default |
|---|---|---|
| `--path DIR` | The repository to check: an existing folder. | `.` |
| `--fix` | First write each generated docs folder index and each `.okf/` section `index.md` that is missing or out of date, printing `fixed PATH` for each (on stderr with `--json`) and a `Next:` line naming them to stage, then check. It changes no other file: not `docs/README.md`, not a hand-written folder index, not `.okf/index.md`. | off |
| `--base REF` | The branch or commit this branch merges into, such as `origin/main`. A decision whose number the branch added since it split from REF fails when REF gives that number to another file, and a same-number finding names the record REF lacks. | none |
| `--json` | Print a JSON list of findings (`check`, `file`, `line`, `message`, `level`). | off |
| `--strict` | Fail on warnings too, such as a summary over 500 words or behind its concepts. | off |
| `--no-drafts` | Also fail on, and list, each decision record whose `status` is `draft`. | off |
| `--summary-current` | Fail when `.okf/summary.md` is behind the concepts that changed after it. The message says to update it or run `kmctl summary ack`. | off |

Exit codes: 0 when nothing fails (warnings included, unless `--strict`), 1
when a check fails or, with `--strict`, when there is a warning, 2 when git
finds no `--base` commit (the reason, with the `git fetch` that fixes it, is
on stderr).

As a pre-commit hook: kmctl's repository offers the hook `kmctl-check`,
which runs `kmctl check` once per commit, without file names. Add
`args: [--fix]` to rewrite the folder and section indexes as you commit; pre-commit then
stops the commit so you can stage them.

### `kmctl handoffs`

List the live handoffs in `.okf/handoffs/`, newest first. Handoffs past their
`stale_after` date are left out; `kmctl review due` lists them.

| Option | Meaning | Default |
|---|---|---|
| `--path DIR` | The repository to read: an existing folder. | `.` |
| `--json` | Print a JSON list of handoffs (`id`, `path`, `title`, `description`, `date`), as `/continue` reads it. | off |

### `kmctl briefing`

Print the session briefing: where knowledge lives, what is due, and the
package's skills, in under 500 tokens. Its first line after the title says
whether the repository is set up: `kmctl init` has run, `.okf/manifesto.md`
has text beyond its headings, and `.okf/architecture/` has a page other than
its index. When one is missing, it tells the agent to ask the user to fill
them in together before any other work; `--json` gives the three as `setup`.
The state line counts what is due and the live handoffs, and ends with
`summary current` or `summary behind: N concepts changed` when there is a
`.okf/summary.md` and git history to tell (`--json`: `state.summary_behind`,
null otherwise). The rules for writing knowledge are not
in it: APM puts them in each harness's rules folder with kmctl's package, so
the briefing says only that the rules your tool loads cover them, and adds
the one rule they lack. The SessionStart hook in kmctl's APM package,
which APM writes, prints this: Claude Code's runs `kmctl briefing`,
Antigravity's runs `kmctl briefing --format antigravity`. It reads and never
writes.

With `--format antigravity` it prints
`{"injectSteps": [{"systemMessage": {"systemMessage": "TEXT"}}]}`, where
`TEXT` is the text briefing, the shape an Antigravity SessionStart hook
prints to put text into the session. It takes the repository from
`workspacePaths[0]` of the JSON object on stdin, which Antigravity sends to
every hook, so it does not depend on the folder the hook runs in. When stdin
is a terminal, empty, not that JSON or names no folder, it uses `--path`:

```
echo '{"workspacePaths": ["/home/me/repo"]}' | kmctl briefing --format antigravity
```

| Option | Meaning | Default |
|---|---|---|
| `--path DIR` | The repository to brief on: an existing folder. | `.` |
| `--json` | Print one JSON object (`routing`, `setup`, `state`, `rules`, `skills`). Not with `--format antigravity`. | off |
| `--format FORMAT` | `text` (the briefing as text) or `antigravity` (the briefing in the JSON an Antigravity SessionStart hook prints, with the repository read from stdin). | `text` |

Exit code: 2 when `--json` and `--format antigravity` are given together.

### `kmctl schema`

`kmctl schema [KIND]`

Print the JSON Schema (draft 2020-12) of one document kind's front matter, or
list the kinds with where each lives and what it is for. The schema is built
from kmctl's own table of kinds (`packages/kmctl/src/kmctl/kinds.py`) when you run it, so it
is what kmctl writes: the fields by their OKF names, which are required, the
legal values and what each one means. Read it before you write a concept or a
page by hand. Nothing checks a file against it yet.

| Argument or option | Meaning | Default |
|---|---|---|
| `KIND` | The kind whose schema to print: `decision`, `practice`, `proposal`, `prototype`, `handoff` (what `kmctl new` writes); `manifesto`, `summary`, `index`, `section-index`, `log` (the bundle files `kmctl init` writes); `architecture` (a diagram page, which no verb writes); `tutorial`, `how-to`, `reference`, `explanation` (`docs/` pages); `docs-index` (`docs/README.md`, the root index you write by hand), `docs-folder-index` (a Diataxis folder's `README.md`, which `kmctl check --fix` generates). | none: list the kinds |
| `--json` | With no kind, print the list as one JSON object of kind to where it lives and what it is for. A kind's schema is JSON either way. | off |

The body is in `x-kmctl-sections`: a list of the `##` sections in order,
`{"pattern": REGEX}` when every heading has one form (the log's dated
sections), `{"last": "Depicts"}` for an architecture page's free sections
that end with Depicts, or `null` for no fixed sections. When sections may
follow the fixed list, `x-kmctl-then` gives their `{"pattern": REGEX}`: a
decision may end with any number of `Correction, YYYY-MM-DD` sections, which
`kmctl decision supersede` appends. A kind with no front
matter (the indexes below the root, the `docs/` indexes, the log) allows no
properties, the root index allows only `okf_version`, and a `docs/` page
allows only `description`, `stale_after`, `verified` and `sources` (ADR 0022). Dates such as
`generated.at` are a date or a UTC timestamp.

Exit code: 1 for an unknown kind, with the list of kinds on stderr.

### `kmctl review due`

List the concepts in `.okf/` and the pages in `docs/` that are due for
review, with the reason for each. A source that resolves to no tracked file
or folder is listed as a notice, not a reason.

A concept is due when its `stale_after` has passed (`stale_after passed`),
when it has no `verified` entry (`unverified`), when a commit after its
verification commit changed one of its `sources` (`source changed: SOURCE`),
or when such a commit changed the concept itself in its body or any front
matter field other than `verified` and `stale_after`
(`edited after verification`). In a decision record, a `status` that went
from `draft` to `stable` is not an edit, so `kmctl decision accept` does not
make a verified record due (ADR 0052). The verification commit is the oldest commit
whose front matter holds the file's newest `verified` entry, so commit order
decides, not dates, and a verification made on a branch survives a squash or
rebase merge (ADR 0032). While that entry is not committed, nothing counts as
changed after it, and a source edit counts only once it is committed.

A `docs/` page is due when its `stale_after` has passed, or by the same
`source changed` and `edited after verification` rules. A page with no
`verified` entry is not due for that alone, and its sources are compared with
the page's own last commit. A docs page's id is its path without `.md`, such as
`docs/how-to/install`; a source resolves from the page's folder, then the
repository root. The `README.md` indexes are left out.

The summary, `.okf/summary.md`, is never listed as `unverified` or for
`stale_after`. It is due, with the reason `concepts changed: ID, ...`, when
a concept (the manifesto, a decision, practice, proposal, prototype
`README.md` or architecture page) changed in a commit that no edit of the
summary and no ack file has in its history, or is changed or new in the
working tree while neither the summary nor an ack file is. A merge commit
does not count as an edit of the summary, so after a merge, an edit one
branch made after its own ack is still listed. Indexes, `log.md`,
handoffs and the summary itself never count, and neither does a change
that touches only `verified` and `stale_after`, the fields `kmctl verify`
writes (ADR 0054). Editing the summary, or `kmctl summary ack`, clears it. Without full git history (no
repository, or a shallow clone) it is not checked.

With `--base REF`, it lists only what the branch made due since it split
from `REF` (the files `git diff REF...HEAD` names). It keeps a
`source changed` reason for a source the branch changed, any other reason for
a page the branch added or edited, and the summary when the branch changed a
concept the summary's reason names (ADR 0055). Those are the pages to read
before review. kmctl's CI action shows this list on a pull request.

| Option | Meaning | Default |
|---|---|---|
| `--path DIR` | The repository to read: an existing folder. | `.` |
| `--base REF` | List only what this branch made due since it split from `REF`, a branch or commit such as `origin/main`. | everything due |
| `--json` | Print one JSON object (`due`, `notices`, `expired_handoffs`, `history_skipped`). | off |

When anything is due, the text output ends with a `Next:` line naming
`kmctl verify`, which clears ids once a person has checked them, and, when
the summary is due, updating it or `kmctl summary ack`.

Exit code: 0, because being due is a report, not a failure. 2 when git
cannot compare `HEAD` with `--base`: the ref names no commit, or the clone is
shallow.

### `kmctl verify`

`kmctl verify ID [ID ...] --by human:<id>`

`kmctl verify FOLDER --by human:<id>`

Record that a person checked one or more concepts or docs pages, so
`kmctl review due` drops them. Give every page the person checked in one
command, such as the ones `kmctl review due --base origin/main` lists. Every
id is checked before any file is written, so when one is refused, nothing is
written; a page named twice, by its id or a folder, is verified once (ADR 0055).
A folder, such as `decisions` or `docs/how-to`, verifies every page under it
that `kmctl review due` lists, leaving out its index and any handoff; give it
only once the person has read every page in it (ADR 0059). A path from the
repository root with `.md`, such as `.okf/decisions/0001-x.md`, names the same
page as its id, so a shell glob like `.okf/decisions/005*` works; a glob that
picks up a folder's `index.md` is refused, and the refusal names the folder
form. For each id, it appends `{by, at}` to the file's `verified` list, with `at` the
current UTC time (`2026-10-17T21:30:00Z`), and changes no other line. A
`verified` field written as one mapping or a flow list is extended in its
place. A concept also gets a line in `.okf/log.md`. The id then stays off
`kmctl review due` until its `stale_after` passes, or a commit after the one
that holds the new entry changes one of its `sources` or the file itself
outside `verified` and `stale_after`. Commit the entry: until then, nothing
counts as changed after it.

Only a person verifies (ADR 0023). An agent runs it only when the person named
in `--by` has read the content and asked for it, never on an audit verdict
alone (ADR 0005). Fix a drifted concept's body first.

A `verified` entry does not clear `stale_after passed`: when the file's
`stale_after` has passed, give `--stale-after`, or the verb refuses.

| Argument or option | Meaning | Default |
|---|---|---|
| `ID` | The id as `kmctl review due` prints it: a concept under `.okf/` without `.md` (`decisions/0001-x`, `manifesto`) or a docs page (`docs/how-to/install`); the same path from the repository root (`.okf/decisions/0001-x.md`); or a folder (`decisions`, `docs/how-to`) for every page in it. One or more; required. | |
| `--by human:<id>` | The person who read it and confirms it: `human:` and a name or email address. Required. | |
| `--stale-after WHEN` | A new `stale_after` for each file, in the forms `kmctl new --stale-after` takes. Required when a file's `stale_after` has passed. | none |
| `--path DIR` | The repository to write in: an existing folder. | `.` |
| `--json` | Print one JSON object (`id`, `path`, `by`, `at`, `stale_after`) per id, one per line. | off |

Output: for each id, `verified ID by BY at AT (PATH)`, then
`stale_after is now WHEN` when `--stale-after` was given; then
`Next: kmctl review due`.

A comment at the end of the `verified:` line, such as `verified: []  # none`,
stays on that line.

Exit code: 1 when kmctl refuses, with the reason on stderr: `--by` does not
start with `human:`, the id names no page or folder of pages (or holds `..`),
the id names a file `kmctl review due` never lists, such as a folder's
`index.md`, the id is a handoff or the handoffs folder (handoffs are never
verified), the front matter is unreadable or
missing, `stale_after` has passed and no `--stale-after` is given, the
`--stale-after` value is not in the future, or the `verified` field is in a
form kmctl cannot extend (the refusal says to rewrite it as a block list).

### `kmctl summary ack`

Record that `.okf/summary.md` still holds after the concepts that changed
since it, so `kmctl review due` drops it. Run it when you have read the
changed concepts and the summary needs no edit. It writes one ack file,
`.okf/.acks/TIME-DIGEST.yaml`:

```yaml
# kmctl summary ack: .okf/summary.md was read against these concepts and still holds.
at: 2026-10-18T20:15:04Z
against:
  - decisions/0002-use-a-queue
```

`at` is the UTC time to the second. `against` holds the ids that `kmctl review
due` listed. A concept that is no longer in the bundle, such as a deleted one,
is left out, and the list is `against: []` when every one was deleted.

Each ack file has its own name: the time, and a digest of `HEAD` and the ids.
Two branches that both ack therefore write two different files, and git merges
them without a conflict (ADR 0048).

The command also deletes two things:

- the ack files that were there, which the new one replaces;
- a `checked` block in the summary's front matter, which kmctl wrote before
  ADR 0048.

It changes no other line and no other file. Commit the ack file with the
concepts. A commit that changes an ack file counts like a commit that changes
the summary, so the summary leaves the `kmctl review due` list.

An ack is an agent's word that the summary holds. It is not a person's review,
which is `kmctl verify` (ADR 0023, ADR 0027). When the summary is current, the
command writes nothing and prints `nothing to ack`.



| Option | Meaning | Default |
|---|---|---|
| `--path DIR` | The repository to write in: an existing folder. | `.` |
| `--json` | Print one JSON object (`path`, `at`, `against`, `file`); `at` and `file` are null when nothing was written. | off |

Output: `checked .okf/summary.md at TIME against ID, ...` (`against none`
when the list is empty), then `Next: kmctl review due`.

Exit code: 1 when kmctl refuses, with the reason on stderr: there is no
`.okf/summary.md`, its front matter is unreadable or lacks `type: summary`,
or there is no git history to tell what changed (not a repository, or a
shallow clone).

### `kmctl new decision`, `kmctl new practice`, `kmctl new proposal`, `kmctl new prototype`, `kmctl new handoff`

`kmctl new KIND 'Title' --description 'One sentence.'`

Create one concept of that kind in `.okf/` with its front matter, heading
skeleton, section index entry and log line. You write the prose. The first
concept of a kind creates its section and links it from `.okf/index.md`.

| Argument or option | Meaning | Default |
|---|---|---|
| `TITLE` | The title; its kebab-case form names the file. Required. | |
| `--description TEXT` | One sentence for the front matter and the index entry. Required. | |
| `--path DIR` | The repository to write in: an existing folder. | `.` |
| `--json` | Print one JSON object (`id`, `path`, `created_section`, `updated`). | off |
| `--key KEY` | Handoffs only: a session key, for example `$CLAUDE_CODE_SESSION_ID`. A handoff with the same key is updated in place instead of refused (ADR 0009). | none |
| `--stale-after WHEN` | When `kmctl review due` lists the concept as due, written as `stale_after`. A duration from now: `30d` days, `12w` weeks, `6m` calendar months, `1y` calendar years (a month end past the new month's last day moves back to it). Or a date: `2027-01-15`, read as its midnight UTC, or a timestamp such as `2027-01-15T08:00:00Z`. It must be in the future, so `0d` and today's date are refused. | `14d` for a handoff, none for the rest |
| `--source PATH` | Not for handoffs: a file or folder the concept describes, written to `sources` as `- resource: PATH`. Repeat it for more; they are written in the order given. It must exist on disk, found the way `kmctl review due` finds sources: from the concept's folder, then `.okf/`, then the repository root, with a leading `/` meaning `.okf/` and `.md` added when needed. Git is not needed, so a file you have not added yet is fine. Once someone verifies the concept, `kmctl review due` lists it when a commit changes a source. | none |
| `--draft` | Decisions only: write `status: draft` instead of `stable`, for a choice written down but not yet accepted (ADR 0031). Once it is accepted, set `status` to `stable` and add a `log.md` line that says so. kmctl refuses it for the other kinds. | off, so `status: stable` |

Exit code: 1 when kmctl refuses, with the reason on stderr.

### `kmctl new doc`

`kmctl new doc TYPE 'Title'`

Create a `docs/` page in its Diataxis folder with front matter and a heading
skeleton, write the folder's generated `README.md` index again, and add a
link to the folder to `docs/README.md` when it has none. The front matter is
`description` (when given), `stale_after` three months ahead and an empty
`sources`; it never writes `verified`. When the folder's `README.md` is
hand-written, kmctl leaves it alone and warns that you must add the entry. It
refuses when `docs/README.md` is missing (run `kmctl init` first) or the page
already exists.

| Argument or option | Meaning | Default |
|---|---|---|
| `TYPE` | The Diataxis type: `tutorial` (a lesson), `how-to` (one task), `reference` (facts) or `explanation` (why). Required. | |
| `TITLE` | The page title; its kebab-case form names the file. Required. | |
| `--description TEXT` | An optional line for the page's `description` front matter and its index entry. | none |
| `--path DIR` | The repository to write in: an existing folder. | `.` |
| `--json` | Print one JSON object (`path`, `created_folder`, `warnings`). | off |

Each type goes in its own folder: `tutorial` in `docs/tutorials/`, `how-to` in
`docs/how-to/`, `reference` in `docs/reference/`, `explanation` in
`docs/explanation/`.

Exit code: 1 when kmctl refuses, with the reason on stderr.

### `kmctl decision accept`

`kmctl decision accept NUMBER`

Accept a draft decision record. Its `status` changes from `draft` to
`stable`, no other line of the record changes, and a line in `.okf/log.md`
names the person: ``- Accepted `decisions/0012-use-a-queue` (human:jasper).``
`kmctl check --no-drafts` then stops listing it. A record verified before
it was accepted stays verified: `kmctl review due` does not count the new
`status` as an edit (ADR 0052).

Only a person accepts a decision (ADR 0050). An agent runs this only when
the person named in `--by` has said yes to the record; CI never does. To
drop a draft instead, delete its file and its line in
`.okf/decisions/index.md`.

| Argument or option | Meaning | Default |
|---|---|---|
| `NUMBER` | The number of the draft decision, for example `12` or `0012`. Required. | |
| `--by human:ID` | The person who accepts it: a name or email address after `human:`. Anything else is refused. | `human:` and git's `user.email` |
| `--path DIR` | The repository to write in: an existing folder. | `.` |
| `--json` | Print one JSON object (`id`, `path`, `by`). | off |

Exit code: 1 when kmctl refuses, with the reason on stderr: the record is
missing or not a draft, `--by` is not a person, or git has no `user.email`
and `--by` is left out.

### `kmctl decision supersede`

`kmctl decision supersede OLD --by NEW`

Mark one decision superseded by another and link the two records both ways.
The old record keeps its body: it gets `status: deprecated` and an appended
Correction section. Write the new record first with `kmctl new decision`.
It rewrites `.okf/decisions/index.md` as `kmctl check --fix` does, so the
old record's entry ends in "(superseded by ADR NNNN)".

| Argument or option | Meaning | Default |
|---|---|---|
| `OLD` | The number of the decision being replaced, for example `3` or `0003`. Required. | |
| `--by NEW` | The number of the decision that replaces it. Required. | |
| `--path DIR` | The repository to write in: an existing folder. | `.` |
| `--json` | Print one JSON object (`old`, `new`) with both concept ids. | off |

Exit code: 1 when kmctl refuses, with the reason on stderr.

### `kmctl decision candidates`

`kmctl decision candidates [--since REF]`

List the changes since the newest decision record that may hold an
unrecorded decision, for the decision-gaps skill to judge (ADR 0047). It
calls no model and writes nothing.

It walks `HEAD`'s first-parent line and lists one change per ticket merge
(`Merge loop/SLUG: ...`), pull request or plain commit. It follows a sync
merge (`Merge remote-tracking branch ...`) into the commits it brought in,
and lists a pull request whose branch holds ticket merges as those tickets.
It leaves out loop state commits (`loop: ...`), release commits and their
pull requests, merges of main into a branch, and placeholder commits.

Each change carries its sha, first parent, kind (`ticket`, `pull` or
`commit`), subject, message, ticket slug and plan when the ticket has one
under `.loop/plans/` or `.loop/archive/`, changed files, `recorded` (the
decision numbers it added or amended), and eight signals that often go with
a choice (a dependency line, a new module, deleted files, a workflow, a
config or schema file, a skill, agent, hook or rule, words such as "instead
of" or "replace", and changes across four or more top-level folders, all
read outside `.okf/` and `.loop/`). Changes come highest score first; the
score is how many signals a change shows.

| Argument or option | Meaning | Default |
|---|---|---|
| `--since REF` | List the changes after this commit, tag or branch. | after the commit that added the newest committed decision record, or the whole history when there is none |
| `--path DIR` | The git repository to read: an existing folder. | `.` |
| `--json` | Print a JSON list, one object per change with the fields above. | off |

Exit code: 1 when kmctl refuses (not a git repository, a repository with
no commits, or a `--since` that names no commit), with the reason on stderr.

### `kmctl mv`

`kmctl mv OLD NEW`

Rename a concept in `.okf/` and rewrite the links to it in `.okf/` and
`docs/`. It runs, in order:

1. Renames the concept's file, or a prototype's folder, within its folder.
   A concept never moves to another folder, so its own relative links still
   resolve. A file git tracks is moved with `git mv`, so the
   rename is staged.
2. Rewrites every link to it (and, for a prototype, to any file in its
   folder) in each page in `.okf/` and `docs/`, the section index entry
   among them. It finds links as `kmctl check` does: inline links and
   reference definitions, outside code fences and code spans. A link keeps
   its form (relative, or `/` from the bundle root in `.okf/` and the
   repository root in `docs/`), its anchor and its angle brackets.
3. For a decision whose number changes, writes the new number for
   `ADR NNNN` in its `title` and `#` heading, and in the text of each link
   to it: `[ADR 0007](0007-use-a-queue.md)` becomes
   `[ADR 0006](0006-use-a-queue.md)`.
4. Writes the new id for the old one in a `checked.against` list in the
   front matter of `.okf/summary.md`, which kmctl wrote before ADR 0048. It
   does not rewrite ack files: no rule reads their ids, and the next
   `kmctl summary ack` replaces them.
5. Appends a line to `.okf/log.md` naming both ids and each concept whose
   links it rewrote. It never rewrites an earlier line, so the old id stays
   in the log's history.
6. Lists, as not rewritten, each line anywhere in the repository but
   `.okf/log.md` and `.loop/`, which are history (the files git does not ignore, or every file outside
   `.git/` without git) that still holds the old id or file name (a
   prototype's `folder/`), or, for a renumbered decision, its old
   `ADR NNNN`. These are paths in `AGENTS.md`, a skill or a script, links in
   code, `sources` in front matter, and mentions in prose. Fix or keep each
   one by hand. A line longer than 160 characters is cut around the match.

It refuses, writing nothing, when `OLD` names no concept in a section (the
summary and manifesto keep their names, and `index` and `log` are not
concepts), when `NEW` is the same id, is in another folder, is not
kebab-case or exists, and, in `decisions/`, when `NEW` does not start with a
four-digit number or another record holds that number.

To renumber a run of decisions, move each one to the lowest free number, in
order, and fix the listed lines after each move. With `0006` free and
`0007` and `0008` after it:

```
kmctl mv decisions/0007-use-a-queue decisions/0006-use-a-queue
kmctl mv decisions/0008-use-a-stream decisions/0007-use-a-stream
```

Moving `0008` first would be refused, since `0007` still holds the number.

| Argument or option | Meaning | Default |
|---|---|---|
| `OLD` | The concept to rename, by its id as `kmctl review due` prints it: its path under `.okf/` without `.md` (`decisions/0008-use-a-queue`), or a prototype's folder (`prototypes/parser-speed`). Required. | |
| `NEW` | Its new id, in the same folder, in kebab-case. A decision's name starts with a four-digit number no other record holds. Required. | |
| `--path DIR` | The repository to write in: an existing folder. | `.` |
| `--json` | Print one JSON object: `old` and `new` (the ids), `path` (the new file from the repository root), `updated` (each file it rewrote, sorted, without `.okf/log.md`) and `mentions` (`[{"file", "line", "text"}]`, the lines not rewritten). | off |

Output: `moved OLD to NEW (PATH)`, an `updated FILE` line for each file
rewritten, a `not rewritten  FILE:LINE  TEXT` line for each mention, then
`Next: fix or keep each line listed as not rewritten, then kmctl check`, or
`Next: kmctl check` when there is none.

Exit code: 1 when kmctl refuses, with the reason on stderr.

### `kmctl plugin patch`

Add what APM cannot install yet for kmctl's package. APM installs,
upgrades and removes the package itself (`apm install`, `apm update`,
`apm uninstall`; the install section of kmctl's README gives the steps per
harness). Run `kmctl plugin patch` after every `apm install` or
`apm update`, in the repository, or with `--scope user` after
`apm install -g`. It never runs APM, so it needs neither uv nor APM on PATH.

It runs, in order:

1. Refuses when `apm.yml` (`~/.apm/apm.yml` with `--scope user`) still
   names kmctl's package the way kmctl v0.3.0 and older did: the string
   `JasperHG90/Knowledge-management/apm#…` (or `JasperHG90/kmctl/apm#…`,
   the repository's new name), or any kmctl entry when
   `apm.lock.yaml` shows the old layout (`virtual_path: plugin`). That old
   package's SessionStart hook goes only with `apm uninstall`, so the
   refusal names the `apm uninstall` to run first (with `-g` at user
   scope), the `{"git": "https://github.com/JasperHG90/kmctl.git", "path": "packages/kmctl/apm", "ref": "vVERSION"}`
   entry to add, where `VERSION` is this kmctl's (with `"path": "apm"` for
   v0.12.2 and older), and the `apm install` to
   run after it.
2. Refuses when `apm.lock.yaml` (`~/.apm/apm.lock.yaml` with
   `--scope user`) lists no kmctl package, naming the same entry to add to
   `dependencies.apm` and the `apm install` to run.
3. Reads from the lock which harnesses APM installed kmctl's package for:
   `claude` when it lists files under `.claude/`, `opencode` when it lists
   files under `.opencode/`, `antigravity` when it lists files under
   `.agents/` other than `.agents/skills/` (APM writes skills there for
   both Antigravity and OpenCode, so a skill alone marks neither). It
   patches those and no others.
4. For `claude`, removes what an older kmctl wrote itself that APM now
   writes, so there is one copy of each:
   - a SessionStart group in `.claude/settings.json` (at user scope, the
     `settings.json` in `$CLAUDE_CONFIG_DIR`) that runs `kmctl briefing`
     and is not recorded in the `apm-hooks.json` APM keeps beside it. Every
     other hook stays.
   - the old claude plugin `kmctl@kmctl` installed for this repository (or,
     with `--scope user`, for the user): `claude plugin uninstall`, then
     `claude plugin prune`, which also removes an okf plugin only kmctl
     needed, then `claude plugin marketplace remove kmctl`, each at the
     plugin's scope. When the `claude` CLI is not on PATH it skips this and
     says so.
5. For `antigravity`, at project scope only, replaces the folder
   `.agents/plugins/kmctl/`, which kmctl alone owns, with `plugin.json` and
   the agents, which APM does not install for Antigravity yet:
   `agents/kmctl-auditor.md` and okf's `agents/bundle-weaver.md` and
   `agents/event-analyzer.md`, translated from Claude Code's format (okf's
   are read from `apm_modules/scaccogatto/okf-skills/agents/`, so it
   refuses when `apm_modules/` is missing). It then takes okf's own Stop
   handler, `bash ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"`, out
   of `.agents/hooks.json`. APM writes that path from the repository root,
   but Antigravity runs hooks in `.agents/`, so it would fail at the end of
   every turn; the Stop hook in kmctl's package runs okf's check instead.
   Only that exact command goes; every other hook stays. Antigravity loads
   `.agents/` only once you trust the repository folder.
6. For `opencode`, at project scope only (at user scope it leaves OpenCode
   alone and prints a note saying so):
   - rewrites the three agents APM copies into `.opencode/agents/` in
     Claude Code's format, which OpenCode skips: `kmctl-auditor.md` and
     okf's `bundle-weaver.md` and `event-analyzer.md` (okf's read from
     `apm_modules/scaccogatto/okf-skills/agents/`, so it refuses when
     `apm_modules/` is missing). Each keeps its `description` and body and
     gets `mode: subagent` and a `permission` map: `"*": deny`, then
     `allow` for each of its tools (Read to `read`, Grep to `grep`, Glob to
     `glob`, Write and Edit to `edit`, Bash to `shell`). Every other key
     goes. The auditor may only read, grep and glob.
   - writes kmctl's four rules to `.opencode/rules/`, without their
     `applyTo` front matter, and adds `.opencode/rules/*.md` to the
     `instructions` list of `opencode.json`, creating the file when it is
     missing and keeping every other key, `mcp` included. OpenCode has no
     rules scoped to paths, so it loads every rule in every session.
   - writes `.opencode/plugins/kmctl.js`, a plugin that runs
     `kmctl briefing --path REPO` once per OpenCode start, without waiting
     for it, and adds its output to the system prompt. kmctl supports
     OpenCode 2.x only. Without a working `kmctl` it adds nothing and
     throws nothing.

   `apm install` writes APM's agents back over the rewritten ones, so run
   patch after every `apm install`. It refuses, leaving every file as it
   was, when `opencode.json` is not a JSON object or its `instructions`
   key is not a list.

Running it again changes nothing. Output: a `note:` line for each thing it
removed or wrote, or a step it skipped, then a line naming the package ref
`apm.lock.yaml` records, the harnesses and the scope, then a `Next:` line
ending with `kmctl doctor` (`kmctl doctor --scope user` at user scope). For
a project install for both harnesses it prints:

```
note: wrote .agents/plugins/kmctl/ (the agents, which APM does not install for Antigravity yet); Antigravity loads it once you trust this folder
note: took APM's okf Stop handler out of .agents/hooks.json, where it cannot run; kmctl's package runs okf's check instead
patched kmctl's package v0.3.0 for claude, antigravity (project scope)
Next: start a new Claude Code session, then open this folder in Antigravity, trust it and start a new session, then kmctl doctor
```

For OpenCode alone the first run prints:

```
note: wrote 9 OpenCode files (.opencode/agents/kmctl-auditor.md, .opencode/agents/bundle-weaver.md, .opencode/agents/event-analyzer.md, .opencode/rules/diagrams-stay-current.md, .opencode/rules/docs-layout.md, .opencode/rules/manifesto-invariants.md, .opencode/rules/okf-bundle.md, .opencode/plugins/kmctl.js, opencode.json): the agents in OpenCode's format, the rules, their .opencode/rules/*.md entry in opencode.json and the briefing plugin; apm install puts APM's agents back, so run kmctl plugin patch after every apm install
patched kmctl's package v0.4.1 for opencode (project scope)
Next: start a new OpenCode session, then kmctl doctor
```

With `--undo` it deletes what patch wrote in this repository and nothing
else: `.agents/plugins/kmctl/`, and for OpenCode the agents while they are
still kmctl's translation, the four rules, the `.opencode/rules/*.md` entry
(and `opencode.json` when nothing else is left in it) and
`.opencode/plugins/kmctl.js`. It prints a `note:` line for each, or
`nothing to undo: kmctl wrote nothing here`, then `Next: kmctl doctor`.
`apm uninstall` removes the rest of kmctl's package. For OpenCode, run
`--undo` first: `apm uninstall` stops on an agent patch rewrote.
With `--scope user` it deletes nothing in this repository: it leaves
`.agents/plugins/kmctl/` and the OpenCode files, which are patched at
project scope only, and prints a note naming them and saying to run
`kmctl plugin patch --undo` here without `--scope user`.

| Option | Meaning | Default |
|---|---|---|
| `--scope SCOPE` | `project` (this repository's `apm.yml`, `apm.lock.yaml`, `.claude/`, `.mcp.json`, `.agents/`, `.opencode/` and `opencode.json`) or `user` (`~/.apm/apm.yml` and `~/.apm/apm.lock.yaml`, and Claude Code's folder, `$CLAUDE_CONFIG_DIR` or `~/.claude`, for a package installed with `apm install -g`). Antigravity and OpenCode are patched at project scope only. | `project` |
| `--undo` | Delete what patch wrote, and nothing else: `.agents/plugins/kmctl/`, and for OpenCode the agents it rewrote, `.opencode/rules/`, the `instructions` entry and `.opencode/plugins/kmctl.js`. Run it before `apm uninstall`. | off |
| `--json` | Print one JSON object: `scope`, `harnesses`, `package_ref` (the ref `apm.lock.yaml` records for the kmctl package; `null` with `--undo`) and `notes`. | off |

Exit code: 1 when kmctl refuses, with
`kmctl plugin patch: refused: REASON; FIX` on stderr; for example an old
`apm.yml` entry, a lock with no kmctl package, an `apm.yml` or
`settings.json` or `opencode.json` that does not parse, an `opencode.json`
whose `instructions` is not a list, a missing
`apm_modules/`, or a failed `claude` command (with its cause).

#### What `apm install` writes, and patch leaves to it

`apm install --target HARNESSES` (with `-g` at user scope) writes every
piece of kmctl's package, merging hooks and MCP servers into the files that
already hold yours:

- For `claude`: the skills to `.claude/skills/`, the agent to
  `.claude/agents/`, the rules, with their `paths:`, to `.claude/rules/`,
  one SessionStart hook that runs `kmctl briefing` into
  `.claude/settings.json` (recorded in `.claude/apm-hooks.json`), and
  okf's MCP server as `bundle` into `.mcp.json`. At user scope the
  hook goes into the `settings.json` in `$CLAUDE_CONFIG_DIR` (by default
  `~/.claude/`) and the server into the user `.claude.json`. The hook
  prints how to install kmctl, at the release the package came from
  (`uv tool install git+https://github.com/JasperHG90/kmctl@vX.Y.Z#subdirectory=packages/kmctl`), and
  exits 0 when kmctl is missing or fails.
  Claude Code asks you to approve a project `.mcp.json` server once.
- For `antigravity`: the skills to `.agents/skills/`; the four rules to
  `.agents/rules/`, each with its globs as one `globs:` string, every
  glob starting with `**/` (Antigravity matches globs against absolute
  paths); and, in `.agents/hooks.json`, one SessionStart hook that runs
  `kmctl briefing --format antigravity` and prints `{}` and exits 0 when
  kmctl is missing or fails, and one Stop hook that runs okf's Stop check
  from the repository root on the first stop of each turn and turns
  okf's `block` into Antigravity's `continue` (it does anything only when
  `.okf/index.md` sets `upkeep: enforced`, and prints `{}` and exits 0
  otherwise); and okf's MCP server as `bundle` in
  `.agents/mcp_config.json`. APM also writes okf's own Stop handler there,
  which patch takes out.
- For `opencode`: the skills to `.agents/skills/`, the same folder as
  Antigravity's; the agents to `.opencode/agents/` unchanged, which patch
  rewrites; and okf's MCP server as `bundle` into the `mcp` key of
  `opencode.json` (`{"type": "local", "enabled": true, "command": ["sh",
  "-c", ...]}`), keeping your other keys. It writes no rules or hooks for
  OpenCode, which patch adds. `apm audit --ci` reports the three rewritten
  agents in both its `drift` and its `content-integrity` checks, so it
  fails for OpenCode even with `--no-drift`.

okf's MCP server runs okf's `okf_mcp.py` at the pinned okf-skills commit
with `uv run`, on the nearest `.okf/` folder above where it starts, so it
needs `uv` on PATH. A server of your own that runs `okf_mcp.py` under
another name stays, and `bundle` is added beside it. When `apm.yml`
limits which packages may run hooks and MCP servers (an `executables:`
block, or the older `allowExecutables:`), APM writes them only for packages
it allows: `apm approve --pending` lists kmctl's package, and `apm approve`
allows it.

`apm uninstall NAME` (with `-g` at user scope) removes all of it, where
`NAME` is `HOST/OWNER/REPO/PATH` from the `git:` URL and `path` of kmctl's
entry, for example `github.com/JasperHG90/kmctl/packages/kmctl/apm`
(`github.com/JasperHG90/kmctl/apm` for v0.12.2 and older). For OpenCode, run
`kmctl plugin patch --undo` first, or `apm uninstall` stops on the
rewritten agents (`Retained user-edited file`). At user scope it
leaves `bundle` in the user `.claude.json`; remove it with
`claude mcp remove bundle --scope user`.

### `kmctl doctor`

Check that kmctl's tools, its installed package for each harness and the
`kmctl init` files are in place. It prints one line per check on stdout,
`ok   ID: DETAIL`, `warn ID: WHAT IS WRONG; THE FIX` or
`fail ID: WHAT IS WRONG; THE FIX`, where the fix is the command to run (or,
for trust, what to do in Antigravity). A `warn` line is for something doctor
cannot judge from here, a harness's CLI this person may not use or trust it
cannot see; it fails nothing.

It writes nothing and uses no network unless `--online`. It reads files,
and the one command it runs is
`uv tool run --offline --from apm-cli==0.33.0 apm --version`, which uses
uv's cache only. It never runs `claude`, `agy` or `opencode`: `claude plugin list` goes
online and writes `.claude.json`, so doctor reads `enabledPlugins` from the
settings files instead.

It finds the harnesses installed from what an install leaves: the
`targets:` in an `apm.yml` that names kmctl's package, the paths
`apm.lock.yaml` lists for that package and its sub-packages (`.claude/`,
`.opencode/`, or `.agents/` outside `.agents/skills/`, which serves both
Antigravity and OpenCode), the kmctl hook or an old kmctl plugin in
`.claude/settings.json`, `.agents/plugins/kmctl/` and
`.opencode/plugins/kmctl.js`. Any one is enough, so a deleted piece is
reported by name rather than hiding the harness. A harness that is not
installed gets no checks.

| Check | Harness | Passes when | Fix on failure or warning |
|---|---|---|---|
| `kmctl.version` | all | Always; the detail is this kmctl's version, which the other checks compare against. | none |
| `dep.uv` | all | `uv` is on PATH. | install uv |
| `dep.git` | all | `git` is on PATH. | install git |
| `dep.apm` | all | `uv tool run --offline --from apm-cli==0.33.0 apm --version` exits 0. | `uvx --from apm-cli==0.33.0 apm --version`, which downloads it once |
| `dep.claude` | claude | `claude` is on PATH. Warns, not fails, when it is not: doctor never runs it, and the harnesses installed here are shared by everyone on the repository, so only someone who uses Claude Code needs it. | install Claude Code |
| `dep.agy` | antigravity | `agy` is on PATH. Warns, not fails, when it is not, as `dep.claude`; the Antigravity IDE puts no `agy` on PATH. | install the Antigravity CLI |
| `dep.opencode` | opencode | `opencode` is on PATH. Warns, not fails, when it is not, as `dep.claude`. | install OpenCode |
| `init.okf` | all, project scope | `.okf/index.md` exists. | `kmctl init` |
| `init.docs` | all, project scope | `docs/README.md` exists. | `kmctl init` |
| `kmctl.harness` | all | A harness is installed; the detail names them. | `apm install --target claude (kmctl's package must be in apm.yml), then kmctl plugin patch` |
| `claude.scope` | claude | Passes, at project scope, when Claude Code is installed at user scope but not here; it says to run `kmctl doctor --scope user`. | none |
| `claude.lock`, `antigravity.lock`, `opencode.lock` | each | `apm.lock.yaml` names kmctl's package at `v<this version>`. | `apm install --target H (kmctl's package must be in apm.yml), then kmctl plugin patch` when the lock or the package is missing; `set kmctl's entry in apm.yml to {"git": "https://github.com/JasperHG90/kmctl.git", "path": "packages/kmctl/apm", "ref": "vVERSION"}, run apm install --target H, then kmctl plugin patch` for another version (the entry has `"path": "apm"` when this kmctl is v0.12.2 or older) |
| `claude.files`, `antigravity.files`, `opencode.files` | each | Every path the lock lists for kmctl's package for the harness (under `.claude/`; under `.agents/`; or under `.opencode/` and `.agents/skills/`) exists, and each file matches the sha256 the lock records. This covers the skills, the rules and, for `claude`, the agent. For `opencode` it skips the agents patch rewrites, which `opencode.agents` checks. | `apm install --target H (kmctl's package must be in apm.yml), then kmctl plugin patch` |
| `claude.okf-skills`, `antigravity.okf-skills`, `opencode.okf-skills` | each | The same for okf's skills (and, for `opencode`, without its rewritten agents). | `apm install --target H (kmctl's package must be in apm.yml), then kmctl plugin patch` |
| `claude.hook` | claude | `.claude/settings.json` (at user scope, the one in `$CLAUDE_CONFIG_DIR`) holds exactly the SessionStart hook kmctl's package ships, which APM writes. | when missing, `apm install --target claude (kmctl's package must be in apm.yml), then kmctl plugin patch`; when changed, `set kmctl's entry in apm.yml to {"git": …, "path": …, "ref": "vVERSION"}, run apm install --target claude, then kmctl plugin patch`, with the same entry as the lock check's fix |
| `claude.okf-mcp` | claude | `.mcp.json` (at user scope, `.claude.json` in `$CLAUDE_CONFIG_DIR`, by default `~/.claude.json`) declares `bundle` running `okf_mcp.py`, which kmctl's package declares and okf names its own server, or another server that runs `okf_mcp.py`. | when missing, `apm install --target claude (kmctl's package must be in apm.yml), then kmctl plugin patch`; when `bundle` runs no `okf_mcp.py`, `take bundle out of .mcp.json` (at user scope, `run claude mcp remove bundle --scope user`) first, since APM skips a server that is already there |
| `claude.old-plugin` | claude | No settings file enables `kmctl@kmctl` or `okf@scaccogatto`: `.claude/settings.json`, `.claude/settings.local.json` and the user `settings.json` in `$CLAUDE_CONFIG_DIR` (a plugin enabled there loads in every repository); at user scope, only the user `settings.json`. The detail names each file. A plugin in the user file does not mark Claude Code as installed in the repository. | per file: `kmctl plugin patch` when `kmctl@kmctl` is enabled (it removes okf too when okf came as its dependency); for `kmctl@kmctl` in the user file at project scope, `claude plugin uninstall kmctl@kmctl --scope user, claude plugin prune --scope user --yes, claude plugin marketplace remove kmctl --scope user`; otherwise `claude plugin uninstall okf@scaccogatto --scope SCOPE`, the scope of the file that enables it |
| `antigravity.plugin` | antigravity | Every file under `.agents/plugins/kmctl/` is what this kmctl writes, `plugin.json` and the translated agents, with none missing or extra. Fails with `apm_modules/ is missing` when okf's agents cannot be read to compare. | `kmctl plugin patch`; for a missing `apm_modules/`, `apm install --target antigravity (kmctl's package must be in apm.yml), then kmctl plugin patch` |
| `antigravity.hook` | antigravity | `.agents/hooks.json` holds the SessionStart hook (`kmctl briefing --format antigravity`) and the okf Stop check that kmctl's package ships, which APM writes. | `apm install --target antigravity (kmctl's package must be in apm.yml), then kmctl plugin patch` |
| `antigravity.apm-hooks` | antigravity | `.agents/hooks.json` does not run `okf-stop-check.sh`. APM writes okf's Stop handler there with a path agy cannot find, so it fails at the end of every turn; every `apm install` puts it back. It also fails when the file is not a JSON object, which agy cannot load. | `kmctl plugin patch`; for a file that is not a JSON object, repair it by hand first |
| `antigravity.okf-mcp` | antigravity | `.agents/mcp_config.json` declares okf's MCP server `bundle` with the command and args kmctl's package declares, which APM writes. | `apm install --target antigravity (kmctl's package must be in apm.yml), then kmctl plugin patch` |
| `antigravity.trust` | antigravity | Checked only when `agy` is on PATH: the repository is in `trustedWorkspaces` of `~/.gemini/antigravity-cli/settings.json`. Antigravity loads `.agents/` only from a trusted folder. Warns, not fails, when it is not: doctor reads only the agy CLI's list and does not check trust given in the Antigravity IDE. | run `agy` in the folder and choose "Yes, I trust this folder" |
| `antigravity.okf-mcp-url` | antigravity | With `--online` only: okf's MCP script URL, which the MCP server runs with `uv run`, answers HTTP 200. | check the network, then run it again |
| `opencode.agents` | opencode | Each agent in `.opencode/agents/` is kmctl's translation into OpenCode's format. It fails after a bare `apm install`, which puts APM's Claude-format copies back; fails with `apm_modules/ is missing` when okf's agents cannot be read. | `kmctl plugin patch`; for a missing `apm_modules/`, `apm install --target opencode (kmctl's package must be in apm.yml), then kmctl plugin patch` |
| `opencode.rules` | opencode | `.opencode/rules/` holds kmctl's four rules as this kmctl writes them, and the `instructions` list of `opencode.json` holds `.opencode/rules/*.md`. | `kmctl plugin patch` |
| `opencode.okf-mcp` | opencode | `opencode.json` declares okf's MCP server `bundle` as a local server running the command kmctl's package declares, which APM writes. | `apm install --target opencode (kmctl's package must be in apm.yml), then kmctl plugin patch` |
| `opencode.hook` | opencode | `.opencode/plugins/kmctl.js` is the briefing plugin this kmctl writes. | `kmctl plugin patch` |

`VERSION` is this kmctl's version. With `--scope user`, a fix runs
`apm install -g` and `kmctl plugin patch --scope user`, and the `init.`,
`antigravity.` and `opencode.` checks are left out: kmctl patches
Antigravity and OpenCode per repository only, and the init files belong to
a repository.

| Option | Meaning | Default |
|---|---|---|
| `--path DIR` | The repository to check: an existing folder. | `.` |
| `--scope SCOPE` | `project` (the install in this repository) or `user` (the install `apm install -g` made: `~/.apm/` and `$CLAUDE_CONFIG_DIR`, by default `~/.claude`). | `project` |
| `--online` | Also check that okf's MCP script URL can be fetched. The only check that uses the network. | off |
| `--json` | Print one JSON object, `{"ok": bool, "checks": [{"id", "harness", "status", "ok", "detail", "fix"}]}`. `status` is `ok`, `warn` or `fail`; `ok` is true unless the status is `fail`, so the top-level `ok` means nothing failed. `harness` is `null` for a check that serves all harnesses; `fix` is `null` for a passed check. The ids are the ones in the table. | off |

Exit code: 0 when no check fails (a warning fails nothing), 1 when any
fails, 2 for a usage error such as a `--path` that is not a folder.

### Environment

| Variable | Used by | Meaning |
|---|---|---|
| `CLAUDE_CONFIG_DIR` | `kmctl plugin patch --scope user`, `kmctl doctor --scope user` | Claude Code's user folder, where the hook's `settings.json` and APM's user-scope skills, agent and rules go; by default `~/.claude`. |
