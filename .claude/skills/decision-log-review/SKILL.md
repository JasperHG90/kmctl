---
name: decision-log-review
description: "Review instructions for .okf/decisions/ records. The kmctl-auditor agent follows them through /audit: does each decision still hold, or has a later decision or the code overtaken it? Use through /audit; read directly when someone asks how decision records are judged."
---

# Decision-log review: does the decision still hold?

A decision record says what was chosen, why, and what was rejected. An
accepted record's existing text is never rewritten: a stale fact gets a
dated line under `## Corrections`, one line per stale fact, and
a decision that no longer holds gets a superseding record
(written with kmctl's `new` tool, then linked with its `supersede` tool).

For each record:

1. List every concrete thing the decision commits the code or the process
   to: a tool, a file layout, a rule, a field, a command, and any claim about
   another part ("the briefing names which skill to use"). Check each one,
   not just the headline.
2. Check the code still does that. Code that does what the record rejected,
   or that contradicts its decision, is drift.
3. Check later records (higher numbers) and the manifesto for anything that
   reverses or narrows it without a supersede link. A later record that
   changes it without saying so is drift on the older record.
4. Check the record itself against the repository's rules for decision
   records (for example the `okf-bundle` rule, or the bundle's own
   index): the sections it must have (such as Context, Decision with the
   rejected alternative, and Consequences), and front matter fields the spec
   or an ADR does not allow. A missing section or an unapproved field is drift.
5. A record a later one changed must link to it, and the later one back. A
   record with `status: deprecated` and a Correction section naming its
   successor is fine as it is; check only that the successor exists and that
   no other field still says it is in force.

6. Check the record against the decision bar: a record is written when a
   choice changes how the team builds software (process, architecture,
   conventions, the toolchain), even when a file in the change holds it,
   unless a check (a test or a lint that fails when someone breaks the
   choice) already enforces it. A record of a product feature, of a choice
   a check already enforces, or of a detail inside a choice another record
   already covers, is `unsure`, with a note that it may not need a record;
   never suggest deleting an accepted one.

`holds` when the code and later records agree with it. `drifted` names what
overtook it and where, and suggests the fix: a dated line under
`## Corrections` for a stale fact, or a superseding record for a changed
decision. A decision about process you cannot see in the repository is
`unsure`.
