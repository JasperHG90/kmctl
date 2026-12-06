---
name: write-docs
description: Write one page in a repository's docs/ for the people who use the project, filed by Diataxis type (tutorial, how-to, reference or explanation). Use this when a change alters what someone using the project sees (a command, option, API, config key, action input, error message or other behaviour), to write or update its page in the same change, and whenever someone asks to document a feature, write a guide, a getting-started walkthrough, a how-to, a CLI or config reference, or a page explaining why something works the way it does, in a repository with a docs/ folder or a kmctl set-up. Internal changes need no page. Not for decisions, design notes or spikes; those go in .okf/.
metadata:
  summary: Write a docs/ page, a tutorial, how-to, reference or explanation, when a change alters what a user sees, or on request.
---

# Write a docs/ page

`docs/` is for people who use the project. Each page has one job, named by its
Diataxis type, and lives in that type's folder. kmctl writes the structure (the
folder, the page's front matter and skeleton, the folder's `README.md` index and
the folder's link in `docs/README.md`); you write the prose.

## 1. Check this belongs in docs/

A decision, a proposal, a design note or a spike's results is not a docs/
page. Those go in `.okf/`, through the `new` tool of kmctl's MCP server with
`kind` `decision`, `proposal` or `prototype`.
A page about a feature that does not exist yet waits until the feature does.

## 2. Pick the type from what the reader is trying to do

| The reader wants to | Type | Read |
|---|---|---|
| learn, by doing something that works in one sitting | `tutorial` | `references/tutorial.md` |
| get one task done, and already knows the basics | `how-to` | `references/how-to.md` |
| look up a fact: a command, an option, a config key | `reference` | `references/reference.md` |
| understand why it is shaped this way | `explanation` | `references/explanation.md` |

If a request mixes two of these ("explain how auth works and show how to set it
up"), it is two pages. Write the one asked for most and offer the other. Read the
reference file for the type you picked before writing.

## 3. Create the page with kmctl

Call the `new` tool of kmctl's MCP server with `kind: doc`, `doc_type` set
to the type, a `title`, and a `description` (one line for the index).

It returns the path it wrote. It refuses when `docs/README.md` is missing (run
`kmctl init` first) or the page already exists (pick another title, or edit the
existing page instead). Do not create the file, the folder or the index entry
yourself: kmctl's format is what `kmctl check` reads.

The page starts with front matter: `description` (its index entry), a
`stale_after` three months ahead and an empty `sources`. List in `sources` the
files the page describes (`- src/cli.py`), so kmctl's `review_due` tool flags the page
when they change. Never add `verified` yourself, and never edit a folder's
`README.md` index: it is generated. If you change a page's title or
description, run `kmctl check --fix` to write the index again.

## 4. Write the prose

Fill in the sections of the skeleton kmctl wrote, following the reference file.
Read the code, `--help` output or config the page describes, so every command
and value on the page is real. Run the commands the page tells a reader to run,
in a scratch copy, and paste what they really print. Keep the title; change
headings only when the content needs it.

Never guess a fact you cannot find in the repository, such as an install URL, a
package name or a version. A reader follows the page literally, so a guessed
command fails them at that step. Look for it (README, `pyproject.toml`, plugin
manifests, hook messages); if it is not there, ask the user, or write
`TODO: <what is missing>` in its place and name it in your report.

## 5. Check and report

Run `kmctl check` (`kmctl check --fix` when it says a folder index is out of
date). It must pass. Report the path of the page and its type in one
line, and name any second page the request suggested.
