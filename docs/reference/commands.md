---
description: "Every kmctl command, subcommand and option."
verified:
  - by: human:jasper
    at: 2026-11-27T20:44:03Z
---

# Commands

## Summary

Every `kmctl` command and option, taken from `kmctl --help` and each
command's `--help`. The CLI holds what people and scripts run; an agent
writes knowledge through the tools of kmctl's MCP server, `kmctl mcp`,
which [MCP tools](mcp-tools.md) lists (ADR 0075). Every command takes `--help` (or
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
| `kmctl check` | Check indexes agree with their folders, decision records carry their file's number, docs front matter has its shape, prototypes have a `README.md`, and links resolve; `--fix` writes the generated docs folder indexes and the `.okf/` section indexes first, `--base` fails a new decision whose number the base branch took and warns when the branch rewrites an accepted decision, and a decision record the change adds is held to length caps. |
| `kmctl briefing` | Print the session briefing: where knowledge lives, the skills, and the rules for reading knowledge. |
| `kmctl accept` | Accept a decision record: a verified entry names the person, and a draft becomes stable. |
| `kmctl doctor` | Check kmctl's tools, its installed package per harness and the `kmctl init` files. |
| `kmctl mcp` | Serve kmctl's verbs as MCP tools over stdio, for a harness that speaks MCP. [MCP tools](mcp-tools.md) lists them. |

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
  each docs folder; init's copy also says that a change to what a user sees
  lands with its page, written with kmctl's `new` tool (kind `doc`). init
  writes no Diataxis folder or page: the `new` tool creates a folder with its
  first page;
- each Diataxis folder's `README.md` index under `docs/`, generated from its
  pages, when the folder exists and the index is missing or generated and out
  of date (see `kmctl check`);
- a starter `.okf/` bundle: `index.md`, `manifesto.md` and `summary.md`, the bundle's first page, which distils what the knowledge
  says as a whole in its four sections (The project, How it works, What it
  has settled, Where it stands), with a line under each saying what goes
  there; the indexes list the concepts;
- a kmctl block between `<!-- kmctl:start -->` and `<!-- kmctl:end -->` in
  each `CLAUDE.md` and `AGENTS.md` that exists. The block lists where each
  kind of knowledge lives, says to start at `.okf/summary.md`, names the
  rules folder of each harness kmctl's package is installed for
  (`.claude/rules/` for Claude Code, `.agents/rules/` for Antigravity,
  as `kmctl doctor` finds them), or both with their tools when it finds
  none, and gives the agent six duties: record with the `new` tool of
  kmctl's MCP server each choice that changes how the team builds software,
  even one a file in the change holds, unless a check (a test or a lint that
  fails when someone breaks it) already enforces it, never rewriting an accepted
  record, name the code a concept describes in `sources` and give anything
  time-bound a `stale_after`, keep
  `.okf/architecture/` matching the code, add or update a `docs/` page in
  its Diataxis folder with the `new` tool (kind `doc`) in the same change
  when the change alters what someone using the project sees (a command,
  option, API, config key, action input or error message; internal changes
  need none) and never edit a folder index by hand (run `kmctl check --fix`),
  update `.okf/summary.md` when a change makes it wrong (nothing checks
  that it is current), and run `kmctl check` before finishing. A `CLAUDE.md` that is a
  symlink to `AGENTS.md` gets one block, and stays a symlink;
- a new `CLAUDE.md` when there is none. Beside an `AGENTS.md` it holds only
  `@AGENTS.md`, because Claude Code reads `AGENTS.md` only when there is no
  `CLAUDE.md` or when `CLAUDE.md` imports it; the import loads `AGENTS.md`
  and its block once. With neither file, `CLAUDE.md` holds the block. A
  `CLAUDE.md` with an `@AGENTS.md` line, beside an `AGENTS.md`, gets no
  block;
- the decision "Keep project knowledge in an OKF bundle", with its index
  entry, when `.okf/decisions/` holds no decision record: no
  `.md` file other than `index.md`, in it or in a folder inside it. Any other
  record counts, whatever its title, so a repository that records the same
  choice in its own words, or moves its decision log into `.okf/decisions/`,
  gets no copy. In a fresh bundle it is `0001`. It is written as a draft,
  so the repository's author accepts it on their first pull request, or
  with `kmctl accept 1`;
- a union merge for the bookkeeping files in `.gitattributes`:
  `.okf/log.md merge=union`, `.okf/index.md merge=union` and
  `.okf/*/index.md merge=union`, under a comment saying what they do. Every
  pull request that adds a concept appends to an index, and a log people
  keep by hand gets lines at its end, so two branches change the same place; with the lines, `git merge` keeps both sides'
  lines instead of stopping. GitHub does not read `.gitattributes`, so a
  pull request page can still report a conflict that a local merge settles
  (ADR 0051).

It writes no `.okf/log.md`, and never changes one you keep by hand: kmctl
writes nothing to the log, and git history is the record (ADR 0066).

It writes no rules: the four knowledge rules (`okf-bundle`, `docs-layout`,
`diagrams-stay-current` and `manifesto-invariants`) come with kmctl's skills
in kmctl's APM package, which `apm install` installs, and init never reads
or writes `.claude/rules/`.

A file that already exists is kept, so it is safe to run again, with five
exceptions. The kmctl block is added to an existing `CLAUDE.md` or
`AGENTS.md`, or replaced when it is already there, and no other text in the
file changes. Writing the first decision into a kept bundle adds its entry to
the kept indexes. Writing `summary.md` or
`manifesto.md` into a kept bundle (a bundle from an older kmctl, say) adds
the page's one entry to the kept `.okf/index.md`, where a fresh index has it
(the summary before the first entry, the manifesto after the summary),
unless it is there already; nothing else in the file changes, so `kmctl check` passes after it. A docs folder index kmctl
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
decision's index entry, a new page's root index entry, a generated docs
folder index, or the union merge lines in `.gitattributes`) or `kept`, then
a `linked PAGE from .okf/index.md` line for each new page it added to a
kept index, and ends with the next steps:
install kmctl's package with APM for the skills and the knowledge rules
and kmctl's MCP server (the install section of kmctl's README: an
`apm.yml` entry, `apm install`), fill the purpose and
invariants in the manifesto (its values are the operator's), add an
architecture page once there is code, and record each choice with the `new`
tool of kmctl's MCP server.

| Option | Meaning | Default |
|---|---|---|
| `--path DIR` | The repository to set up: an existing folder. | `.` |
| `--json` | Print one JSON object with `created`, `skipped`, `updated`, `warnings` and `linked` (the new pages it added to a kept `.okf/index.md`) lists. | off |

Run `kmctl init` again after upgrading kmctl: it replaces the kmctl block
with this release's and writes each docs folder index that is missing. It
leaves your `docs/README.md` alone, so after upgrading from a kmctl that
listed every page there, `kmctl check` warns until you link each folder's
index from it. Bumping kmctl (or the CI action's ref) without running
`kmctl init` or `kmctl check --fix` fails `kmctl check` once, on each
missing folder index, with that fix in the message. kmctl v1.0 has no
`update` verb; `kmctl init` and `apm install` cover what it did, and an
install made with APM 0.33.0 switches once, as
[Upgrade from v0.18 to v1.0](../how-to/upgrade-from-v0-18-to-v1-0.md) shows.

#### What `apm install` writes

`apm install --target HARNESSES` (with `-g` at user scope) writes every
piece of kmctl's package, merging hooks and MCP servers into the files that
already hold yours:

- For `claude`: the skills (kmctl's and okf's four: `okf`, `validate`,
  `backfill`, `visualize`) to `.claude/skills/`, okf's
  two agents (`bundle-weaver`, `event-analyzer`, copies kmctl ships) to
  `.claude/agents/`, the rules, with their `paths:`, to `.claude/rules/`,
  the hook script to `.claude/hooks/claude/kmctl-briefing.sh`, one
  SessionStart hook that runs it with `sh` into `.claude/settings.json`
  (recorded in `.claude/apm-hooks.json`), and
  okf's MCP server as `bundle` and kmctl's as `kmctl` into `.mcp.json`. At user scope the
  hook goes into the `settings.json` in `$CLAUDE_CONFIG_DIR` (by default
  `~/.claude/`) and the server into the user `.claude.json`. The hook
  prints how to install kmctl, at the release the package came from
  (`uv tool install git+https://github.com/JasperHG90/kmctl@vX.Y.Z#subdirectory=packages/kmctl`), and
  exits 0 when kmctl is missing or fails.
  Claude Code asks you to approve a project `.mcp.json` server once.
- For `antigravity`: the skills, kmctl's and okf's four, to
  `.agents/skills/`; the four rules to
  `.agents/rules/`, each with its globs as one `globs:` string, every
  glob starting with `**/` (Antigravity matches globs against absolute
  paths); the hook script to `.agents/hooks/antigravity/kmctl-briefing.sh`
  and, in `.agents/hooks.json`, one SessionStart hook that runs it as
  `sh "./hooks/antigravity/kmctl-briefing.sh"` (agy runs hooks in
  `.agents/`); the script prints `kmctl briefing --format antigravity`, or
  `{}` when kmctl is missing or fails, and exits 0; and okf's MCP server as
  `bundle` in `.agents/mcp_config.json`. kmctl's package ships no Stop
  hook.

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
(`github.com/JasperHG90/kmctl/apm` for v0.12.2 and older). At user scope it
leaves `bundle` in the user `.claude.json`; remove it with
`claude mcp remove bundle --scope user`.

### `kmctl check`

Check that indexes agree with their folders, that each decision record
carries its file's number, that a new decision record fits the length caps,
that `docs/` page front matter has its shape, that each prototype has a
`README.md`, and that links resolve.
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
- When `.okf/` holds a concept beyond what `kmctl init` writes (its
  manifesto, summary and first decision) and no Diataxis folder holds a
  page, check warns that `docs/` has no page for people who use the project,
  counting any pages outside the four folders (check `docs-empty`). It is a
  warning, so check exits 0 for it unless `--strict` is given
  ([ADR 0087](../../.okf/decisions/0087-check-warns-never-fails-on-a-grown-bundle-with-no-user-docs.md)).

In `.okf/`, each section's `index.md` (such as `.okf/decisions/index.md`)
must list every concept in its folder, and every entry must link a file that
exists (check `index`). `kmctl check --fix` writes each one from its folder:
the lines above its first list item (its heading) stay, without git's
conflict lines, and below them comes one entry per concept in path order, in
the form the `new` tool writes, `- [title](file): description`, from the
concept's front matter. In `.okf/decisions/index.md`, the deprecated
records come last, after a blank line and a `## Superseded` heading, so the
live decisions stand apart; `kmctl check` passes an index in the old flat
order, because it judges which entries an index lists, not their order. A
deprecated decision's entry ends in `(superseded by ADR N)` when its
description does not already open with "Superseded by ADR N." and its body
holds the `> Superseded by [ADR N](...)` line superseding
writes under its title (or, in an older record, the dated
`superseded by [ADR N](...)` line under `## Corrections` or a
`Superseded by [ADR N](...)` line). A part supersede's "The <part> is
superseded by" line adds no marker. Before it writes the indexes,
`kmctl check --fix` gives each deprecated decision that names its
replacement only at its end the top line
`> Superseded by [ADR N](file) on YYYY-MM-DD.` under its title (the date
from that line or the `## Correction, YYYY-MM-DD` heading above it; none
when neither has one) and starts its `description` with
"Superseded by ADR N.", keeping the old line; it adds each mark once.
Anything else written by
hand below the heading is dropped, so an index left with conflict lines, or
with both sides of a union merge, is fixed by one `kmctl check --fix`, and a
second run changes nothing. `.okf/index.md` is never rewritten.

In `.okf/decisions/`, a record `NNNN-slug.md` whose `title` or `#` heading
starts with `ADR` and a number must carry the file's number `NNNN`; another
number is an error (check `decision`). Two records whose file names start
with the same number are an error too, reported for each of them: two
branches that both wrote a decision take the same number, and git
merges them without a conflict. Each finding names the exact call to
kmctl's `mv` tool, `kmctl's mv tool (old decisions/OLD, new decisions/NEW)`,
that moves that record to the next free number, if the branch added it.
With `--base REF`, the finding names the one call that moves the record REF
lacks, to the next number free in
both the working tree and REF. `--base` also catches the clash before REF is
merged in: a record whose number no record held where the branch split
from REF (`git merge-base HEAD REF`), and that REF gives to another file, is
an error, with the `mv` call that fixes it. A rename that keeps the number,
on either side, is no clash. When both same-number records are new on the
branch, the finding says either one may move. `kmctl check --fix --base REF`
makes the one move the finding names; a clash it cannot pin on one record,
such as two records new on the branch, or any clash without `--base`, it
leaves for you. kmctl's CI action passes `--base origin/BASE` on a pull
request. [Keep decision numbers unique](../how-to/keep-decision-numbers-unique.md)
says how to keep a duplicate off main. The entry in `decisions/index.md` that
links a record must read the record's `title`, as the `new` tool writes
it, or just `ADR NNNN`; other text is an error (check `index`), as an entry
that links a missing file is. When the title starts with the wrong number,
the entry is checked against that title with `ADR NNNN` in its place, and a
wrong entry is told that corrected title.

With `--base REF`, a decision that was `status: stable` where the branch
split from REF, and that has a line there the working tree changed or
removed, is a `warning` (check `rewrite`) at the first such line. An
accepted record keeps its text as written, so the warning names the fix: a
dated line under `## Corrections` (`- YYYY-MM-DD: <fact>.`), one line per
stale fact, or, when the decision itself changed, a superseding record
(kmctl's `new` tool, then its `supersede` tool). Added lines, front
matter, the link targets the `mv` tool rewrites, a record that was a draft
and a record the branch removed are not compared, so a line added under
`## Corrections` and the `supersede` tool raise nothing. Like any warning, it fails the
check only with `--strict`.

A decision record a change adds is held to length caps (check
`decision-length`): a body over 500 words, a target rather than a limit, or
a `description` over 25 words is a `warning`, and so is a body over 700
words or a `description` over 40 words, whose message names that higher
cap. Like any warning, length fails
the check only with `--strict`. The body counts the words outside the front
matter, up to the first `## Supersedes`, `## Corrections` or older `## Correction` heading,
without HTML comments. The caps check new records only: with `--base REF`, a
record whose file the branch added since it split from REF; without
`--base`, an untracked record or one added since HEAD; outside a git
repository, every record. An edit to a record that already exists is never
checked, however long it is. Each finding names the count, the cap and the
fix. kmctl's CI action passes `--base` on every pull request.
[Decision records](decision-records.md) gives the shape and the caps.

Each entry of a decision's `related` front matter must be a path from
`.okf/` with a leading `/` to a file or folder that exists inside it, such as
`/decisions/0012-slug.md` (check `related`); one that is not is an `error`.

A decision record that is a draft, or that is new as the caps count new,
must be filled in (check `decision-unfilled`): each `## Context`,
`## Decision`, `## Consequences` or `## Revisit when` section it has that
holds only blank lines and HTML comments is an error, as is each such
template subsection (Who this affects under Context; What becomes easier,
What becomes harder and Risks we accept under Consequences, which is then
judged by them alone), and so is each line that holds `TODO`,
`TBD` or `FIXME` as an uppercase word outside a code span or a fenced code
block. A missing section and a lowercase `todo` pass. An accepted record
that is not new is never checked.

A decision record that is new, as the caps count new, and is not a draft
holds no HTML comment outside its front matter, a code span or a fenced code
block (check `decision-comment`): each one is an `error` at its line.
`kmctl accept` removes them when it accepts a draft, so a record fails only
when it was written stable or edited after it was accepted. A draft keeps
the `new` tool's writing tips until it is accepted, and an accepted record
that is not new is never checked.

In `.okf/`, the body of `summary.md` (outside its front matter, counted as
words between spaces) holds at most 500 words; over that is a `warning`
naming the count and the limit (check `summary`). Nothing checks that the
summary is current: the agent updates it when a change makes it wrong
(ADR 0069).

With `--no-drafts`, each decision record whose `status` is `draft` is an
error (check `draft`), at the line of its `status`, with the
`kmctl accept` command that clears it. Without the flag, a draft
passes. With `--base REF` too, only a draft the branch adds fails: one whose
file is not in `.okf/decisions/` at `git merge-base HEAD REF`. A draft already
there never fails, even when the branch edits it (ADR 0072). kmctl's CI action
sets both flags on a pull request that is ready for review, so a pushed
draft passes until then.

With `--no-drafts`, a decision record the change adds whose `status` is not
`draft` and whose `verified` has no entry with `by: human:<id>` is an error
too (check `unaccepted`): it was written stable, by an agent or by hand, and
nobody accepted it. Added means added since the split with `--base`, and
added since HEAD or untracked without it. A rename, such as `mv` makes, is
not an add, so the records a repository already holds are never judged.
Never set `status` by hand; `kmctl accept` clears this error too.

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
| `--fix` | First add the superseded-by line under the title and the "Superseded by ADR N." description prefix to each deprecated decision that names its replacement only at its end, then write each generated docs folder index and each `.okf/` section `index.md` that is missing or out of date, printing `fixed PATH` for each (on stderr with `--json`) and a `Next:` line naming them to stage, then check. With `--base`, it first moves each decision record the branch added whose number the base took to the next number free on both sides, as kmctl's `mv` tool does, rewriting its title, heading and the links to it in any page, and prints each file it moved or rewrote. Then it prints, as `left FILE:LINE  TEXT`, each line that still says the moved record's old `ADR NNNN`, id or file name, which it cannot rewrite (a code comment, say), leaving out each line the base holds as it is, since after a merge those are about the base's record that keeps the number; change each one that means the moved record; when it cannot move a record, such as one whose file name is not kebab-case, it exits 2 with the reason. Without `--base`, it changes nothing else: no existing line of a record, not `docs/README.md`, not a hand-written folder index, not `.okf/index.md`. | off |
| `--base REF` | The branch or commit this branch merges into, such as `origin/main`. A decision whose number the branch added since it split from REF fails when REF gives that number to another file, and a same-number finding names the record REF lacks. A changed line of a decision that was stable at the split is a warning. A decision record is new, and held to the length caps, only when the branch added its file since the split. | none: a record is new when it is untracked or added since HEAD |
| `--json` | Print a JSON list of findings (`check`, `file`, `line`, `message`, `level`). | off |
| `--strict` | Fail on warnings too, such as a summary over 500 words. | off |
| `--no-drafts` | Also fail on, and list, each decision record whose `status` is `draft`, and each one the change adds with no `verified` entry naming a person (check `unaccepted`); with `--base`, only those the branch adds. kmctl's CI action sets it once a pull request is ready for review. | off |

Exit codes: 0 when nothing fails (warnings included, unless `--strict`), 1
when a check fails or, with `--strict`, when there is a warning, 2 when git
finds no `--base` commit or no commit where HEAD split from it (the reason,
with the `git fetch` that fixes it, is on stderr). The draft and length
checks never fall back to every record.

As a pre-commit hook: kmctl's repository offers the hook `kmctl-check`,
which runs `kmctl check` once per commit, without file names. Add
`args: [--fix]` to rewrite the folder and section indexes as you commit; pre-commit then
stops the commit so you can stage them.

### `kmctl briefing`

Print the session briefing: where knowledge lives and the package's skills,
in under 500 tokens. It briefs on the nearest folder with `.okf/`: the one
given (`--path`, by default the current directory), or one above it, stopping
at the folder with `.git`, so a session started in a subfolder gets its
repository's briefing. Its paths start at the repository, so from a subfolder
it says where that is: `Knowledge in the repo at ../..:`. When there is no
such folder, it says that kmctl is not initialized.

Its first line after the title says
whether the repository is set up: `kmctl init` has run, `.okf/manifesto.md`
has text beyond its headings, and `.okf/architecture/` has a page other than
its index. When one is missing, it tells the agent to ask the user to fill
them in together before any other work. When `.okf/` holds a concept beyond
what `kmctl init` writes and no Diataxis folder holds a page, the line ends
with a softer note: `Docs: no page in docs/ yet; write one when a change
alters what a user sees.` `--json` gives the four as `setup`
(`initialized`, `manifesto_written`, `architecture_detailed`,
`docs_unstarted`). Its Verbs line names the `new` tool for a draft decision
and, with kind `doc`, for a tutorial, how-to, reference or explanation page
when a change alters what a user sees. Each skill's line is its SKILL.md's
`metadata.summary` when it has one, else its description's first sentence
cut at 12 words.
It has no due count, because the `review_due` tool runs on demand
(ADR 0070). The rules for writing knowledge are not
in it: APM puts them in each harness's rules folder with kmctl's package, so
the briefing says only that the rules your tool loads cover them, and adds
the two reading rules they lack: a page the `review_due` tool lists is a
lead to check, and a deprecated record is replaced, so use the one its top
line names. When one of okf's four skills (`okf`, `validate`,
`backfill`, `visualize`), or for Claude Code one of okf's two agents, is
installed at neither project nor user scope, it adds one line naming what
is missing and the fix: `apm install`, then `kmctl doctor`. The
SessionStart hook in kmctl's APM package, a script APM deploys, prints
this: Claude Code's runs `kmctl briefing`, Antigravity's runs
`kmctl briefing --format antigravity`. It reads and never writes, and the
hook exits 0 whatever it prints.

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
| `--path DIR` | The repository to brief on, or a folder in it: an existing folder. | `.` |
| `--json` | Print one JSON object (`routing`, `setup`, `rules`, `skills`, `okf_missing`). Not with `--format antigravity`. | off |
| `--format FORMAT` | `text` (the briefing as text) or `antigravity` (the briefing in the JSON an Antigravity SessionStart hook prints, with the repository read from stdin). | `text` |

Exit code: 2 when `--json` and `--format antigravity` are given together.

### `kmctl accept`

`kmctl accept NUMBER [--by human:<id>]`

Accept a decision record that no person has accepted yet: a draft, or a
record with another status whose `verified` names no person. It gets one
`verified` entry naming the person and the UTC time to the second, and a
draft's `status` changes from `draft` to `stable`; any other status, such as
`stable` or `deprecated`, stays as it is:

```yaml
status: stable
verified:
  - by: human:jasper
    at: 2026-11-30T12:00:00Z
```

It also removes every HTML comment in the body outside a code span or a
fenced code block, such as the writing tips the `new` tool leaves under each
heading, with the blank line each leaves behind; a comment inside a line is
cut from the line. A written record holds no comments, and `kmctl check`
fails one a change adds that still does (check `decision-comment`). No other
line of the record changes, and nothing is written to `log.md`. The
output names the person: `accepted decisions/0012-use-a-queue by human:jasper
(PATH)`. `kmctl check --no-drafts` then stops listing it. Every way to
accept a decision writes this entry through the same library function,
`kmctl.accept.accepted_text`, which `kmctl.accept.accept` writes and the CI
action's Commit suggestion is built from (ADR 0068, ADR 0072). It refuses a
record that is not filled in: an empty `## Context`, `## Decision` or
`## Consequences` section, or a `TODO`, `TBD` or `FIXME` outside code
([Decision records](decision-records.md#filled-in-before-it-is-accepted)).

Only a person accepts a decision (ADR 0068). A person runs this in a
terminal. An agent asks through the `accept` tool of kmctl's MCP server,
which shows the person a dialog and writes only when they press Accept.
Where the client shows no dialog, the agent runs this itself, but only once
the person has said accept in chat; `--by` then names them by their `gh`
login. CI never accepts: it posts a Commit suggestion the author commits.
It replaces `decision accept`, which is gone with no alias. To
drop a draft instead, delete its file and its line in
`.okf/decisions/index.md`.

| Argument or option | Meaning | Default |
|---|---|---|
| `NUMBER` | The number of the decision, for example `12` or `0012`. `kmctl check --no-drafts` lists the ones no person has accepted. Required. | |
| `--by human:ID` | The person who accepts it: a name or email address after `human:`, written as the entry's `by`. Anything else is refused. | `human:` and the login `gh api user` gives |
| `--path DIR` | The repository to write in: an existing folder. | `.` |
| `--json` | Print one JSON object (`id`, `path`, `by`, `at`, `status`, the record's status now). | off |

Exit code: 1 when kmctl refuses, with the reason on stderr: the record is
missing, already has a `verified` entry naming a person, or is not filled
in (the refusal names each empty section
and each line with a TODO), `--by` is not a person, its `verified` field is in a
form kmctl cannot extend, or `--by` is left out and `gh api user` gives no
login (gh is missing or not signed in; the refusal says to give `--by`).

### `kmctl doctor`

Check that kmctl's tools, its installed package for each harness and the
`kmctl init` files are in place. It prints one line per check on stdout,
`ok   ID: DETAIL`, `warn ID: WHAT IS WRONG; THE FIX` or
`fail ID: WHAT IS WRONG; THE FIX`, where the fix is the command to run (or,
for trust, what to do in Antigravity). A `warn` line is for something doctor
cannot judge from here, a harness's CLI this person may not use or trust it
cannot see; it fails nothing.

It writes nothing and uses no network unless `--online`. It reads files,
and the only commands it runs are
`uv tool run --offline --from apm-cli==0.39.3 apm --version`, which uses
uv's cache only, and `opencode --version` when an opencode install exists.
It never runs `claude` or `agy`.

It finds the harnesses installed from what an install leaves: the
`targets:` in an `apm.yml` that names kmctl's package, the paths
`apm.lock.yaml` lists for that package and its sub-packages (`.claude/` or
`.agents/`), and the kmctl SessionStart hook in `.claude/settings.json` or
`.agents/hooks.json`. Any one is enough, so a deleted piece is
reported by name rather than hiding the harness. A harness that is not
installed gets no checks.

| Check | Harness | Passes when | Fix on failure or warning |
|---|---|---|---|
| `kmctl.version` | all | Always; the detail is this kmctl's version, which the other checks compare against. | none |
| `dep.uv` | all | `uv` is on PATH. | install uv |
| `dep.git` | all | `git` is on PATH. | install git |
| `dep.apm` | all | `uv tool run --offline --from apm-cli==0.39.3 apm --version` exits 0. | `uvx --from apm-cli==0.39.3 apm --version`, which downloads it once |
| `dep.claude` | claude | `claude` is on PATH. Warns, not fails, when it is not: doctor never runs it, and the harnesses installed here are shared by everyone on the repository, so only someone who uses Claude Code needs it. | install Claude Code |
| `dep.agy` | antigravity | `agy` is on PATH. Warns, not fails, when it is not, as `dep.claude`; the Antigravity IDE puts no `agy` on PATH. | install the Antigravity CLI |
| `init.okf` | all, project scope | `.okf/index.md` exists. | `kmctl init` |
| `init.docs` | all, project scope | `docs/README.md` exists. | `kmctl init` |
| `kmctl.harness` | all | A harness is installed; the detail names them. An opencode install alone counts. | `apm install --target claude (kmctl's package must be in apm.yml)` |
| `claude.scope` | claude | Passes, at project scope, when Claude Code is installed at user scope but not here; it says to run `kmctl doctor --scope user`. | none |
| `claude.lock`, `antigravity.lock` | each | `apm.lock.yaml` names kmctl's package at `v<this version>`. | `apm install --target H (kmctl's package must be in apm.yml)` when the lock or the package is missing; `set kmctl's entry in apm.yml to {"git": "https://github.com/JasperHG90/kmctl.git", "path": "packages/kmctl/apm", "ref": "vVERSION"}, run apm install --target H` for another version (the entry has `"path": "apm"` when this kmctl is v0.12.2 or older) |
| `claude.files`, `antigravity.files` | each | Every path the lock lists for kmctl's package for the harness (under `.claude/` or `.agents/`) exists, and each file matches the sha256 the lock records. This covers the skills, the rules and, for `claude`, okf's two agents. | `apm install --target H (kmctl's package must be in apm.yml)` |
| `claude.okf-skills`, `antigravity.okf-skills` | each | The same for okf's four skills, which the lock lists as four entries from okf-skills; the detail names a skill the lock or the folder lacks. | `apm install --target H (kmctl's package must be in apm.yml)` |
| `claude.hook` | claude | `.claude/settings.json` (at user scope, the one in `$CLAUDE_CONFIG_DIR`) holds exactly one kmctl SessionStart hook, and it runs the `kmctl-briefing.sh` script APM deployed. It fails on the inline hook APM 0.33.0 wrote for kmctl v0.18 and older. | when missing, `apm install --target claude (kmctl's package must be in apm.yml)`; for the old inline hook, the switch in [Upgrade from v0.18 to v1.0](../how-to/upgrade-from-v0-18-to-v1-0.md) |
| `claude.okf-agents` | claude | okf's two agents, `bundle-weaver.md` and `event-analyzer.md`, are in `.claude/agents/` (at user scope, in `~/.claude/agents/`, where `apm install -g` writes them). kmctl's package ships copies of them. | `apm install --target claude (kmctl's package must be in apm.yml)` |
| `claude.okf-mcp` | claude | `.mcp.json` (at user scope, `.claude.json` in `$CLAUDE_CONFIG_DIR`, by default `~/.claude.json`) declares `bundle` running `okf_mcp.py`, which kmctl's package declares and okf names its own server, or another server that runs `okf_mcp.py`. | when missing, `apm install --target claude (kmctl's package must be in apm.yml)`; when `bundle` runs no `okf_mcp.py`, `take bundle out of .mcp.json` (at user scope, `run claude mcp remove bundle --scope user`) first, since APM skips a server that is already there |
| `claude.kmctl-mcp` | claude | `.mcp.json` (at user scope, `.claude.json` in `$CLAUDE_CONFIG_DIR`) declares kmctl's own MCP server `kmctl` as kmctl's package does: `uvx --from` kmctl's git URL at the tag of this kmctl's version, with `#subdirectory=packages/kmctl`, then `kmctl mcp`. | when missing, `apm install --target claude (kmctl's package must be in apm.yml)`; when it differs, `take kmctl out of .mcp.json` first, since APM skips a server that is already there |
| `antigravity.hook` | antigravity | `.agents/hooks.json` holds the SessionStart hook that runs the deployed `kmctl-briefing.sh`, which kmctl's package ships and APM writes. It fails on the inline hook APM 0.33.0 wrote for kmctl v0.18 and older. | `apm install --target antigravity (kmctl's package must be in apm.yml)`; for the old inline hook, the switch in [Upgrade from v0.18 to v1.0](../how-to/upgrade-from-v0-18-to-v1-0.md) |
| `antigravity.okf-stop` | antigravity | `.agents/hooks.json` holds no okf Stop handler as APM 0.33.0 wrote it (`bash ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"`), with a path agy cannot find, so it fails at the end of every turn. It also fails when the file is not a JSON object, which agy cannot load. | the switch in [Upgrade from v0.18 to v1.0](../how-to/upgrade-from-v0-18-to-v1-0.md); for a file that is not a JSON object, repair it by hand first |
| `antigravity.okf-mcp` | antigravity | `.agents/mcp_config.json` declares okf's MCP server `bundle` with the command and args kmctl's package declares, which APM writes. | `apm install --target antigravity (kmctl's package must be in apm.yml)` |
| `antigravity.kmctl-mcp` | antigravity | `.agents/mcp_config.json` declares kmctl's own MCP server `kmctl` with the command and args kmctl's package declares at this kmctl's release, which APM writes. | `apm install --target antigravity (kmctl's package must be in apm.yml)`; when it differs, take `kmctl` out of `.agents/mcp_config.json` first |
| `antigravity.trust` | antigravity | Checked only when `agy` is on PATH: the repository is in `trustedWorkspaces` of `~/.gemini/antigravity-cli/settings.json`. Antigravity loads `.agents/` only from a trusted folder. Warns, not fails, when it is not: doctor reads only the agy CLI's list and does not check trust given in the Antigravity IDE. | run `agy` in the folder and choose "Yes, I trust this folder" |
| `antigravity.okf-mcp-url` | antigravity | With `--online` only: okf's MCP script URL, which the MCP server runs with `uv run`, answers HTTP 200. | check the network, then run it again |
| `opencode.install` | all | The opencode install `scripts/install_opencode.py` stages: the payload's `wiring.json` names this kmctl's version and the okf commit it pins, exactly one plugin link points at a staged shim, a `--dest` one included (project and user scope together load the plugin twice), and `opencode --version` is 2.0.24 or newer. Passes when opencode is not installed, as opencode is not an APM target; warns when the install exists but `opencode` is not on PATH, and when a project's pinned kmctl finds a shared payload another release staged; a payload linked only from this project's `.opencode` fails instead. | `scripts/install_opencode.py` from a kmctl checkout; for the version, upgrade opencode |

`VERSION` is this kmctl's version. With `--scope user`, a fix runs
`apm install -g` with no `kmctl init` after it, and the `init.` and
`antigravity.` checks are left out: Antigravity installs per repository
only, and the init files belong to a repository.

| Option | Meaning | Default |
|---|---|---|
| `--path DIR` | The repository to check: an existing folder. | `.` |
| `--scope SCOPE` | `project` (the install in this repository) or `user` (the install `apm install -g` made: `~/.apm/` and `$CLAUDE_CONFIG_DIR`, by default `~/.claude`). | `project` |
| `--online` | Also check that okf's MCP script URL can be fetched. The only check that uses the network. | off |
| `--json` | Print one JSON object, `{"ok": bool, "checks": [{"id", "harness", "status", "ok", "detail", "fix"}]}`. `status` is `ok`, `warn` or `fail`; `ok` is true unless the status is `fail`, so the top-level `ok` means nothing failed. `harness` is `null` for a check that serves all harnesses; `fix` is `null` for a passed check. The ids are the ones in the table. | off |

Exit code: 0 when no check fails (a warning fails nothing), 1 when any
fails, 2 for a usage error such as a `--path` that is not a folder.

### `kmctl mcp`

`kmctl mcp`

Serve kmctl's verbs as MCP tools over stdio, for a harness that speaks MCP.
A harness starts it and talks to it over stdin and stdout; you do not run it
by hand. kmctl's APM package declares it for Claude Code and Antigravity, run
by `uvx` at the package's release tag, and `kmctl doctor` checks it
(`claude.kmctl-mcp`, `antigravity.kmctl-mcp`). [MCP tools](mcp-tools.md)
lists every tool, its inputs and what it returns. It takes no options.

### Environment

| Variable | Used by | Meaning |
|---|---|---|
| `CLAUDE_CONFIG_DIR` | `kmctl doctor --scope user` | Claude Code's user folder, where the hook's `settings.json` and APM's user-scope skills, agents and rules go; by default `~/.claude`. |
