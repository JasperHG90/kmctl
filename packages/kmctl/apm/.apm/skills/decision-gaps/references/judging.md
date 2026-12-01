# Judging one batch of changes

You judge whether each change in a batch made a decision that no decision
record covers. You read the repository; you write nothing in it.

Each change is an object from the `candidates` tool of kmctl's MCP server: `sha`,
`parent`, `kind`, `subject`, `message`, `slug`, `plan`, `files`,
`recorded`, `signals`, `score`.

## Read

For each change, read what you need, in this order, and stop once you can
answer:

1. The subject and message.
2. The plan's Intent section when `plan` is set (`git show SHA:PLAN`, or
   the file in the working tree): the ticket's own account of what it
   changes and why.
3. `git diff --stat PARENT SHA`, and the diff of a file
   (`git diff PARENT SHA -- PATH`) when the message does not say what was
   chosen.
4. The decision index as it stood before the change:
   `git show PARENT:.okf/decisions/index.md` (skip when the repository has
   no `.okf/decisions/`).

## Answer one of three

- **record-only**: every file the change touches is under `.okf/` or
  `.loop/` and it adds a record: it only records a choice made elsewhere.
  This answer wins over covered.
- **covered**: otherwise, `recorded` is not empty, or a record in the index
  before the change covers its choice. A change that added or amended a record
  wrote its reason down in that same change; count it covered even when
  the amendment is short, and mention a thin one under *note*.
- **missing**: the change makes a choice that passes the decision bar, and
  no record covers it. The bar, word for word as kmctl's rules state it:
  "A decision record is written when a choice changes how the team builds
  software (process, architecture, conventions, the toolchain), even when a
  file in the change holds it, unless a check (a test or a lint that fails
  when someone breaks the choice) already enforces it. A product feature is
  not a decision by itself, and neither is a detail inside a choice already
  recorded: "we use prek" needs a record; "we add a pytest hook to prek"
  does not." A config or workflow file that only holds the choice is not a
  check. The choice must also pick one option
  among real alternatives that a later contributor could reasonably
  question or reverse. These count:
  - architecture, package and module boundaries, dependencies;
  - how the project is built, tested in CI, released, installed or
    licensed, including which checks are required and how CI jobs are
    split when the change picked one way over another;
  - security posture, such as how credentials and third-party code are
    trusted;
  - working process and conventions the team follows.

  A change that extends a practice is still missing when no record covers
  the practice itself; say the practice started earlier.
- **not a decision**: a product feature or a detail of one (a new command
  or verb, what a command writes or prints, an option, a default, a message,
  a hook the product ships to its users), a choice a check already
  enforces (a test or a lint that fails when someone breaks it; the check
  is the record), a detail inside a choice already recorded, a bug fix, a
  refactor that chooses nothing, docs or test changes, or a choice built
  the way an existing decision says.

Most false alarms are product features and their details dressed up as
choices: a new `doctor` verb, a warning level for a check, a prompt shown
at a terminal, an optional question in a template, how the tool installs
for one more editor. Ask: does it change how the team builds the software,
rather than what the software does? Is there an alternative someone would
argue for, and would losing the reason hurt? If not, it is not a decision.

## Return

One block per change, every change in the batch:

```
SHA(8) | covered | missing | not a decision | record-only | subject (short)
- choice: <the choice, one sentence> (covered and missing)
- instead of: <the option turned down, if the change shows one>
- why: <what a later contributor could question; or which record covers it; or why it is not a decision>
- note: <anything the user should check, optional>
```
