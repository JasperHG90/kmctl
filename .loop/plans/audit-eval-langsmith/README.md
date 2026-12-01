---
type: plan
title: 'Plan: audit-eval-langsmith'
description: A small gold set for the CI reread agent lives as a LangSmith dataset, and each prompt or model is scored on it as a LangSmith experiment whose rows show recall, precision, severity agreement and stability and link each run's trace.
tags:
- plan
generated:
  by: process:loopctl/2.4.0
  at: '2026-11-29T18:59:09+00:00'
slug: audit-eval-langsmith
epic: null
depends_on: []
priority: null
schema_version: '2.0'
---

# audit-eval-langsmith

Relayed from: none

## Intent

The operator, 2026-11-29, asked how to tell whether the audit is any good
and whether that needs a gold set; on the proposal of a small one, "I want
this tightly integrated with langsmith."

**Measured today.** Nothing scores the reread agent (`action/agent.py run`,
ADR 0060). Over the 9 runs whose reports sit in the latest PR 83 artifact
(run 46298086473, `history/` 001 to 008 plus `report.json`), the agent
raised 9 findings (1 high, 4 medium, 4 low) and marked all 9 fixed itself
in later runs; nobody checked either call. spike:audit-keeps-state/1 found
5 findings, over 6 runs, on pages the run before had checked and passed:
each is a miss by the earlier run or noise by the later one, and nothing
tells which. Real history alone gives at most 9 labelled positives, all
from one pull request, and no harmless change with a known empty answer.
That ceiling is why the set adds seeded cases.

**What lands.** A prototype, `new:.okf/prototypes/audit-eval/README.md`,
with every script and case definition behind its numbers:

- **Gold set, about 27 cases, three kinds.** Each case pins a commit of
  this repository, a base, an optional previous report, and the expected
  findings (page path, a line range on the page, severity), or none.
  - *Seeded mistakes* (about 10): a scripted code change at the pinned
    commit that breaks a claim a page makes, in a file that page names in
    `sources`, so the change is in the reread's scope.
  - *Harmless changes* (about 8): a refactor or reformat of a source file
    that leaves every claim true. Expected: no findings.
  - *Real cases* (9): one per PR 83 run in the artifact's `history/`,
    replayed at its head with its previous report. A finding a later run
    marked fixed is expected; a finding a later run raised on a page this
    run passed, with the page and its sources unchanged in between, is a
    miss this run should have caught. All 9 head commits are in the
    repository today.
- **LangSmith dataset.** A script creates or updates one dataset from the
  case definitions, one example per case, so the cases in git and in
  LangSmith stay the same.
- **Experiments.** A script runs the agent on every case through
  `langsmith.aevaluate()`, 3 repetitions, with a prompt file and a model
  (Bifrost's OpenAI-compatible endpoint via `--base-url`, today
  `ollama/deepseek-v4.1-flash`) named on the command line, so each
  prompt or model is one experiment on the same dataset. The agent runs
  in-process per case on a worktree at the case's commit; each run's
  agent, model and tool spans sit under that case's row in the experiment.
- **Evaluators, in code.** A predicted finding matches an expected one
  when the page path is the same and the cited lines overlap the expected
  range. Per case: recall, precision, severity agreement on matched
  findings, and stability (do the 3 repetitions agree). An LLM judge runs
  only when a finding names the right page but its lines do not overlap
  and it could be the same mistake.
- **Shared reread path.** `action/agent.py` gives the reread (scope,
  prompt, previous report, `run_agent`) one function that returns the
  `Report` and does not start or stop tracing, which `run` and the
  experiment both call, so the experiment scores the code CI runs and not
  a copy of it.

It worked when, with `LANGSMITH_API_KEY` and the Bifrost key set,
`new:.okf/prototypes/audit-eval/evaluate.py` updates the dataset and runs an
experiment whose LangSmith page shows recall, precision, severity
agreement and stability per case, each row linking its agent runs'
traces; and the prototype README records the baseline experiment for the
current `action/prompt.md` and model, with its link, its four scores and
its cost.

Not in scope: running experiments in CI, changing the prompt or model
(a later ticket uses the baseline to argue for one), and gold sets for
`kmctl` or `kmaudit` audits.

The operator runs anything that needs the real service: this devcontainer
has no LangSmith key and no Bifrost key.

## Problems

- P1: Nothing measures whether the reread agent's findings are right or complete: over PR 83's 9 runs it raised 9 findings and marked all 9 fixed itself, and 5 findings landed on pages an earlier run had passed with no way to tell misses from noise
- P2: A prompt or model change cannot be compared with the current one except by reading pull request comments by hand, since no fixed case set or scored runs exist
- P3: The agent's traces sit at the LangSmith agent address apart from any score, so a badly scored case cannot be opened at its trace

## Goals

- G1: The operator can read the agent's recall, precision, severity agreement and stability on a fixed gold set
- G2: Prompt and model variants are compared as LangSmith experiments on one dataset, each case's scores linked to the traces of the runs behind them

## Outcomes

### O1: `run` and the experiment share one in-process reread call
- kind: support
- goal: G2
- fixes: P2
- needs: none
- touches: `action/agent.py`, `tests/test_agent.py`
- checked by: tests that the shared function returns the same `Report` `run` writes for the offline function model, starts and stops no tracing itself, and that `run`'s existing tests still pass
- seen by: calling code

### O2: The gold set's case definitions and the script that builds them
- kind: support
- goal: G1
- fixes: P1
- needs: none
- touches: `new:.okf/prototypes/audit-eval/cases.yaml`, `new:.okf/prototypes/audit-eval/build_cases.py`, `new:tests/test_audit_eval_prototype.py`
- checked by: tests that every seeded change applies at its pinned commit and touches a source of the page it targets, every harmless change applies and touches a source of some page, every real case's head commit exists, and `build_cases.py` rebuilds the real cases from a saved PR 83 `history/`
- seen by: operator

### O3: Code evaluators score recall, precision, severity agreement and stability
- kind: support
- goal: G1
- fixes: P1
- needs: none
- touches: `new:.okf/prototypes/audit-eval/evaluators.py`, `new:tests/test_audit_eval_prototype.py`
- checked by: offline tests on hand-made reports: path plus line overlap matching, an empty expected set, a severity mismatch, 3 repetitions that disagree, and that the LLM judge is asked only for a same-page finding whose lines do not overlap
- seen by: calling code

### O4: One script updates the LangSmith dataset and runs an experiment with traces under its rows
- kind: behaviour
- goal: G2
- fixes: P3
- needs: O1, O2, O3
- touches: `new:.okf/prototypes/audit-eval/evaluate.py`, `new:tests/test_audit_eval_prototype.py`
- checked by: an offline test that runs the experiment target on one seeded case with the function model and a local receiver standing in for LangSmith, and sees the agent's spans carry the case run as their parent and go to the experiment project with no agent header (the setup spike:audit-eval-langsmith/3 names: `configure(project_name=...)`, no `LANGSMITH_AGENT_*`, a fixed experiment name, the row run's OTel context around the agent run); the operator's first live run, linked in the README
- seen by: operator

### O5: The prototype README records the baseline experiment
- kind: support
- goal: G1
- fixes: P2
- needs: O4
- touches: `new:.okf/prototypes/audit-eval/README.md`, `new:.okf/prototypes/audit-eval/baseline.json`, `.okf/prototypes/index.md`
- checked by: a test that the README's four baseline scores match the numbers `evaluate.py --summary` prints for the recorded experiment results committed beside it as `baseline.json`, and an eval row that the README names the experiment link, model, prompt commit and cost
- seen by: operator

### O6: The records follow where eval traces go
- kind: support
- goal: G2
- fixes: P3
- needs: O4
- touches: `.okf/decisions/0063-the-agent-traces-to-langsmith-over-otlp-when-asked.md`
- checked by: an eval row that ADR 0063 carries a Correction saying experiment runs trace to their experiment while CI and local runs keep the agent address
- seen by: operator

## Could invalidate this plan

- 1. Trace placement: under `aevaluate()`, the agent's OpenTelemetry spans (from `langsmith.integrations.otel.configure()` and `Agent.instrument_all()`) might go to the agent address ADR 0063 set up, or to no run at all, rather than nest under the experiment row's target run. LangSmith 0.16.2 treats agent and project addressing as exclusive (`address.py`: only an agent address receives traces). If no setting nests them, "each run's trace under its experiment row" fails and O4 and O6 change shape. spike:audit-eval-langsmith/3 settled the SDK side: with `start_tracing` as written the spans go to the agent address in a trace of their own, but `configure(project_name=EXPERIMENT)` with no `LANGSMITH_AGENT_*` variables, a fixed experiment name passed to `aevaluate`, and the agent run inside the row run's OTel context (a `NonRecordingSpan` built from `get_current_run_tree()`) puts `invoke_agent` in the row's trace with the row run as parent, exported to the experiment project only. Still open: whether the live service joins that 8-byte parent span id to the row's REST run, which only a live run with a key shows; the operator runs one row and checks the UI.
- 2. In-process target: the experiment calls the reread in-process per case, as an async `aevaluate()` target with more than one case at a time, each on its own worktree. If instrumentation set once per process mixes spans between concurrent cases, or the target contract forces a subprocess (which would not carry the run's trace context), the shared-call design of O1 and the trace link of O4 do not hold. spike:audit-eval-langsmith/2 settled it: two cases ran at once through `aevaluate(max_concurrency=2)` in one process, after one `configure()` and one `instrument_all()`, each with `action/agent.py`'s Workspace on its own directory; each case's spans carried only its own row run's trace and each read only its own directory, and agent.py holds no module state that leaked.
