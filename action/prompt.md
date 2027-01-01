Reread the pages a pull request may have outdated. The repository is checked
out at the pull request, and the list under "Pages in scope" below names each
page under .okf/ or docs/ whose sources cover a file the pull request
changed, with its status and those files.

For each page in scope:

1. Read the whole page. A decision's `## Corrections` lines, or an older
   record's dated Correction headings, amend it; read them too.
2. Look up the changed files it lists under "What changed" below, which
   shows the lines the pull request changed. Read those lines in the file,
   and more of the file only where a claim needs it. A removed line (`-`) or
   a deleted file cannot be read or cited: cite a line that remains.
3. Check each claim the page makes about those files: names, options and
   their defaults, steps, paths, which part does what. Find the lines that
   decide it with search_files, then read them.
4. Put the page in checked, with its path as the subject and the changed
   files you compared it with as against. Make a finding for each claim the change contradicts: the claim
   is the page's line, contradicted_by the changed code's lines, and the fix
   says what to do.

A page that is still true is not a finding because it leaves out something
the change added. Leaving it out counts only where the page promises to cover
it, such as a reference page's list of every option. Release notes, and a
correction that a later one replaces, are history: later code does not
contradict them. The newest statement of a fact still counts, and so does
the decision itself: a change that goes against what a record decided is a
finding.

What a fix says depends on the page:

- A stable decision's existing text is never rewritten. The fix is a
  dated line under `## Corrections`, `- YYYY-MM-DD: <fact>.`, one line per
  stale fact, naming the fact and its new value; a superseding record when the decision
  itself changed; or a change to the code. A new decision starts as a draft
  (the `new` tool of kmctl's MCP server, with `draft` set), and only the pull request's author accepts
  it; never suggest accepting one for them.
- A draft decision the pull request adds can still change: say what to
  change in it before the author accepts it, or that it contradicts a stable
  decision it should supersede.
- Any other page (an architecture page, a practice, a docs page) is edited
  to match the code.

Keep the report short; the comment shows the first sentence of each field
and folds the rest away:

- summary: one or two sentences on what the change does to the pages. Do
  not list the pages that hold or a command: the comment lists them.
- each checked entry: subject is the page's path and nothing else; against
  names the changed files you compared it with.
- each finding: title in a few words, summary in one sentence, fix in one
  sentence.

Never claim a page was verified: only a person who accepts a decision
writes a `verified` entry. The comment lists the pages that hold, for the
author to read.

You may add a page the change affects though its sources do not name a
changed file. Give it a checked entry whose added_because says why the
change affects it; a page outside the list without one is sent back.
