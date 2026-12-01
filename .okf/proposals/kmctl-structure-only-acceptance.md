---
type: proposal
title: "kmctl structure only acceptance"
description: "The checks that run once the kmctl-structure-only epic has landed: end to end in Claude Code, Antigravity and CI, whether each pain point is gone, and the new decisions to review."
tags: [proposal]
generated:
  by: process:kmctl/0.18.0
  at: 2026-11-30T16:34:48Z
---

# kmctl structure only acceptance

The epic `kmctl-structure-only` ([proposal](kmctl-structure-only.md)) lands
as twelve loop tickets, each with its own signed eval. Those evals check each
piece. This page lists what no single ticket checks: the whole flow, end to
end, in each place people use it, and whether the complaints that started the
epic are gone. Run these once every ticket in the epic is done. They live
outside the loop for now.

## End to end

Each check names what to run and what passing looks like.

**Run on 2026-12-01, before the release** (kmctl served from a local git
server tagged as the release; only the host differs from a real install):

| Check | Result |
|---|---|
| 1. Claude Code | Passed. Briefing to the agent, `decisions`, `new` and the accept dialog; ADR written `stable` with `verified: human:JasperHG90`. Doctor's one failure was the expected local server URL. |
| 2. Antigravity | Passed. Briefing to the agent (not shown on screen), tools through the MCP server, an unasked draft, accept cancels and names `kmctl accept N`, no Stop-hook error. |
| 3. Thin CLI | Passed. Seven verbs; nine removed verbs exit 2. |
| 4. CI on a real pull request (#92) | Passed. Draft PR: no comment, no `audit` status. Ready: one Commit suggestion, `audit` pending, `knowledge` fails only on the draft it adds. The click made a commit by the author; `knowledge` turned green. It also found the action tests failing on every pull request run (fixed: `action-tests-ignore-the-runner`). |
| 5. Two branches | Passed. No hand edits, no `log.md`; the duplicate number fails with the exact `mv`. |
| 6. Install from the git URL | Waits for the release. |

Found on the way and landed: `draft-prs-stay-quiet`,
`accept-only-filled-decisions`, `decision-recall-under-the-bar`,
`decision-quality-after2`, `action-tests-ignore-the-runner`,
`docs-start-here`.

1. **Claude Code, a fresh repository.** Install kmctl with APM from the git
   URL at the release tag, run `kmctl update`, open a session. Pass: the
   briefing appears once; `kmctl doctor` reports the MCP server as configured;
   the agent lists open decisions with the `decisions` tool, creates a draft
   with `new`, and on "accept it" a dialog asks you, and only your Accept
   writes `status: stable` plus a `verified` entry naming you.
2. **Antigravity, the same repository.** Open `agy`. Pass: the briefing
   appears; the agent reaches kmctl's tools through the MCP server; asked to
   accept, it says no dialog can show and names `kmctl accept N` and the pull
   request suggestion; no Stop hook error at the end of a turn (`kmctl update`
   removed APM's broken okf handler).
3. **The thin CLI.** `kmctl --help` lists exactly `init`, `update`, `check`,
   `briefing`, `accept`, `mcp` and `doctor`. `kmctl accept N` by hand writes
   the same bytes as the MCP tool and the suggestion.
4. **CI on a real pull request.** A branch adds a draft decision and changes
   a page's source. Pass: the `suggest` job posts one Commit suggestion with
   the Decision sentence and a link; clicking it makes a commit by you that
   starts CI; CI passes with no summary, ack or review-due failure; a draft
   already on `main` does not fail this pull request; a decision numbered
   like one `main` took fails with the exact `kmctl mv`.
5. **Two branches at once.** Two branches each add a concept and a decision.
   Pass: merging both needs no hand edits; any `.okf/` index conflict is fixed
   by `kmctl check --fix`; no `log.md` conflict.
6. **Install from the git URL.** `uvx --from git+...@TAG#subdirectory=packages/kmctl kmctl mcp`
   starts the server in Claude Code and Antigravity; the version matches the
   lock's pin.

## The pain points

Each complaint from the meeting of 2026-11-30 and the team feedback, with
the measure that says whether it is gone.

| Complaint | Measure | Before | Target | After (2026-12-01) |
|---|---|---|---|---|
| Too many decision records | Bar precision on the gold set (`.okf/prototypes/decision-quality/`) | 0.58 | clearly higher, recall kept above 0.85 | **missed**: 0.62 (intervals overlap), recall 0.53; after `decision-recall-under-the-bar`, arm after2: 0.69 and recall 0.64, within noise. Next lever is the operator's: the bar's scope (ADR 0071) or how the writer reads "already enforced" |
| Records too long, "Claude-ish" | Bodies over 200 words on the gold set | 0.73 | under 0.3; none over 400 | **met**: 0.0, none over 400 (median 156 words, was 281) |
| Hard to read | Model readability rating, validated against the operator (rho 0.67) | median 4 | median 5 | **missed**: median 4; shape compliance 0.29, follow-up `decision-shape-compliance` |
| Ceremony costs speed | Steps a person takes on a pull request with no decision | verify, ack, review due | none | met in code; check by hand in the end-to-end checks |
| Admin of accepting | Steps to accept one draft | `kmctl decision accept` in a terminal | one click, or one dialog answer | met in code (Commit suggestion; MCP dialog); dialog check by hand pending |
| Merge conflicts | Pull requests that conflict in `log.md` or an `.okf/` index | 67 of 186 commits touched the log; 9 of 33 merges re-resolved the decisions index | none by hand | met in code (no log; indexes rebuilt by `kmctl check --fix`); check on two branches |
| People don't know what to do when | The explainer page, read by someone new | none | they act on it unaided | page written; needs a new reader |

The first three come from `kmctl-decision-quality-after`. The others need a
real pull request or two (checks 4 and 5 above) and one person new to
kmctl reading `docs/explanation/what-you-do-and-when.md`.

## Decisions to review

The operator wants to review the new decisions the epic writes. As each
ticket lands, its records go here.

- [ADR 0066](../decisions/0066-kmctl-writes-nothing-to-the-log.md): kmctl
  writes nothing to the log (`kmctl-drop-log-writes`).
- [ADR 0067](../decisions/0067-review-due-compares-each-page-with-its-own-last-commit.md):
  verify removed; review due compares each page with its own last commit
  (`kmctl-cut-ceremony`).
- [ADR 0068](../decisions/0068-accepting-a-draft-decision-names-the-person.md):
  accepting a draft writes `verified` naming the person (`kmctl-cut-ceremony`).
- [ADR 0069](../decisions/0069-the-summary-is-best-effort-with-no-ack-and-no-freshness-check.md):
  the summary is best-effort, with no ack and no freshness check
  (`kmctl-drop-summary-ack`).
- [ADR 0071](../decisions/0071-a-decision-record-is-for-a-choice-that-changes-how-the-team-builds.md):
  the decision bar; a draft for the operator to accept (`kmctl-decision-bar`).
- [ADR 0070](../decisions/0070-review-due-runs-on-demand-not-in-the-briefing-or-ci.md):
  review due runs on demand, not in the briefing or CI
  (`kmctl-briefing-ci-explainer`).
- [ADR 0072](../decisions/0072-a-pull-request-fails-only-on-the-drafts-it-adds-and-its-author-accepts-them-by-commit-suggestion.md):
  a pull request fails only on the drafts it adds, and its author accepts one
  by Commit suggestion (`kmctl-accept-by-suggestion`; checked live on PR #91).
- [ADR 0073](../decisions/0073-new-decision-records-are-short-plain-and-capped-in-length.md): new decision records are short, plain
  and capped in length (`kmctl-short-decisions`).
- [ADR 0074](../decisions/0074-agents-drive-kmctl-through-its-mcp-server-and-accept-a-decision-only-through-a-dialog.md): agents drive kmctl through its MCP
  server and accept a decision only through a dialog (`kmctl-mcp-server`).
- [ADR 0075](../decisions/0075-kmctl-s-cli-keeps-the-verbs-people-and-scripts-run-and-agents-use-its-mcp-server.md):
  kmctl's CLI keeps the verbs people and scripts run, and agents use its MCP
  server (`kmctl-thin-cli`). It supersedes ADRs 0018, 0021 and 0024 in full
  and parts of nine others.

## Open questions found on the way

- **The bar and product features.** The operator's gold labels mark five
  product features as decisions, against the bar's "a product feature is
  not a decision by itself"
  (the decision-quality prototype, `.okf/prototypes/decision-quality/`). Settle the wording or the labels before the after arm runs.
- **The decision-gaps skill under the bar.** Its old judge answers, rescored
  under the bar, keep recall (14 of 15) but fall to 36% precision, so its
  prototype now says "do not build". Rerunning `judge.py` with the bar in its
  prompt (about $3) and the skill's evals through skill-creator (paid agent
  sessions) would say whether the skill earns its place again.
- **Accept ADR 0071.** The decision bar's record lands as a draft for the
  operator to accept. The decision-gaps skill's eval grader 02 now follows
  the bar (a choice its own change enforces with a test needs no record);
  if you reject the bar, that grader goes back with it.

- **Release before anyone installs from main.** kmctl's APM package pins the
  MCP server to the current release tag (v0.18.0), which has no `kmctl mcp`.
  The next release's `release.py set` moves the pin to a tag that has it;
  until then an install from main gets a server that does not start (the
  session and the CLI still work). Cut that release before check 1 above.
- **The audit skill in Antigravity, by hand.** `kmctl-thin-cli` taught the
  audit skill to review each batch itself in Antigravity, which has no
  `kmctl-auditor` agent. Run it once: in a consumer project, `apm install
  --target antigravity`, then `kmctl update`, trust the folder, and run
  `/audit decisions` in agy. Record the result in the audit skill's
  `evals/results.md`.
- **Turning the summary off.** Stub ticket `kmctl-summary-optional`: the file
  is the switch, with no config file.
