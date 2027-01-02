---
type: architecture
title: "Architecture overview"
description: "The parts of kmctl (the CLI modules, the APM package and the GitHub Action) and how they connect."
generated:
  by: claude-opus/5.5
  at: 2026-10-16
tags: [architecture, diagram]
status: stable
verified:
  - by: human:jasper
    at: 2026-11-27T20:42:36Z
  - by: human:jasper
    at: 2026-11-29T10:15:20Z
  - by: human:jasper
    at: 2026-11-30T06:42:35Z
---

# Architecture overview

kmctl has four parts (manifesto, Parts). The CLI in `packages/kmctl/src/kmctl/`
does every step a script can do and is the only part that writes knowledge. The APM
package in `packages/kmctl/apm/` (two skills, copies of okf's two agents and the knowledge rules) calls the
CLI and holds no logic of its own beyond relaying it. The action in
`action.yml` and `action/` calls the CLI in its default checks mode; its
audit mode runs `action/agent.py`, a whole audit agent of its own that needs
nothing from kmctl (ADR 0017). Its suggest mode runs the same script with
kmctl's `accept.py` from the action's own checkout (ADR 0072), and
`checks.py`'s `decision_renumbers` to comment on each decision record whose
number the base took. Both audits read and report only.
APM installs the package from the consumer's `apm.yml`, writing its skills,
SessionStart hooks, okf's MCP server, kmctl's own MCP server (`kmctl mcp`,
ADR 0074) and per-harness rules (ADR 0014,
ADR 0020), okf's four skills and copies of okf's two agents (ADR 0079);
the user then runs `kmctl init` once. The skills
and agents reach the bookkeeping through `kmctl mcp`'s tools; the CLI keeps
the verbs people and scripts run. `kmctl doctor` reads what an install left, without writing
or using the network, and names each missing or changed piece with its
fix. The fourth part, the kmctl-starter template in `copier.yml` and
`starter/`, generates a project that installs the other three (ADR 0025).
Releases come from
two workflows and the scripts in `scripts/` (ADR 0012).

```mermaid
flowchart LR
    subgraph package["packages/kmctl/apm/ (kmctl's APM package)"]
        apmPkg["apm.yml<br/>name, the one version,<br/>okf skill folders pinned"]
        rules["instructions/*.instructions.md<br/>the four knowledge rules"]
        writeDocs["skills/write-docs"]
        gaps["skills/decision-gaps<br/>judges candidates, reports only"]
        okfAgents["agents/bundle-weaver, event-analyzer<br/>copies of okf's, pinned"]
    end

    subgraph kmaudit["packages/kmaudit/ (kmaudit, its own package; ADR 0043)"]
        claimsPkg["src/kmaudit/<br/>claims, checks, ui, coverage;<br/>.kmaudit/NAMESPACE.sqlite per folder"]
        mcpPy["mcp_server.py<br/>kmaudit mcp: the verbs as MCP tools,<br/>the agents' only way in"]
        judgePy["judge.py, settings.py, tracing.py<br/>the judge tool (off by default)"]
        extract["apm/ skills/extract-claims"]
        writeChecks["apm/ skills/write-checks"]
        extractor["apm/claude/ agents/kmaudit-claims-extractor<br/>Read, Grep, Glob, MCP tools; Haiku"]
        checkWriter["apm/claude/ agents/kmaudit-check-writer<br/>Read, Grep, Glob, MCP tools; Haiku"]
    end

    subgraph cli["packages/kmctl/src/kmctl/ (kmctl CLI)"]
        app["__init__.py<br/>Typer app"]
        pinPy["pin.py<br/>hand-off to the lock's pin,<br/>newer-release line"]
        scaffold["scaffold.py<br/>init"]
        checks["checks.py<br/>check"]
        briefing["briefing.py<br/>briefing"]
        kmctlMcp["mcp_server.py<br/>kmctl mcp: new, accept, supersede,<br/>mv, check, review_due,<br/>schema, decisions, candidates"]
        reviewDue["review_due.py<br/>review_due tool"]
        concepts["concepts.py<br/>new tool: decision|practice|<br/>proposal|prototype"]
        docs["docs.py<br/>new tool: doc"]
        docsIndex["docs_index.py<br/>docs folder indexes"]
        supersede["supersede.py<br/>supersede tool"]
        candidatesPy["candidates.py<br/>candidates tool"]
        mvPy["mv.py<br/>mv tool"]
        acceptPy["accept.py<br/>accept (CLI and tool)"]
        decisionsPy["decisions.py<br/>decisions tool"]
        summaryPy["summary.py<br/>summary.md's path<br/>and word limit"]
        pluginPy["plugin.py<br/>hook mark, MCP entries, lock reader,<br/>okf skill and agent names"]
        doctorPy["doctor.py<br/>doctor: reads the install,<br/>runs apm --version offline"]
        antigravityPy["antigravity.py<br/>.agents/hooks.json readers:<br/>kmctl hook, 0.33.0 okf Stop handler"]
        okf["okf.py<br/>reads front matter"]
        kinds["kinds.py<br/>the table of kinds, schemas"]
    end

    subgraph action["action.yml (GitHub Action)"]
        ci["action/knowledge-ci.sh<br/>mode: checks"]
        agentPy["action/agent.py run (PydanticAI)<br/>mode: audit, after previous;<br/>read_file, search_files, list_files"]
        prompts["action/prompt.md<br/>the one task"]
        artifact["report_name artifact<br/>report.json, report.md,<br/>transcript.json, history/"]
        publishPy["action/agent.py publish<br/>mode: publish, its own job,<br/>GH_TOKEN, pull-requests: write"]
        suggestPy["action/agent.py suggest<br/>mode: suggest, its own job,<br/>GH_TOKEN, pull-requests: write"]
    end

    subgraph release["releases (ADR 0012, ADR 0081)"]
        releaseYml[".github/workflows/release.yml<br/>by hand, package kmctl or kmaudit:<br/>checks the bumped tree, opens the<br/>version pull request with its notes<br/>and posts its four required statuses"]
        ciYml[".github/workflows/ci.yml<br/>skips a version bump's merge on main<br/>and a notes-only push to release/TAG"]
        releaseTag[".github/workflows/release-tag.yml<br/>on a packages/kmctl/apm/apm.yml or<br/>packages/kmaudit/apm/apm.yml change on main"]
        releasePy["scripts/release.py<br/>current, manifest, set, tag, compare,<br/>check-range, has-statuses"]
        releaseNotes["scripts/release_notes.py<br/>.github/release-notes/TAG.md"]
        nextVersion["scripts/next_release_version.py"]
        wheelChecks["scripts/check_wheel.py<br/>scripts/smoke_wheel.py"]
        starter["copier.yml and starter/<br/>the kmctl-starter template (ADR 0025)"]
    end

    apmCli["apm install, run by the user<br/>in the consumer (kmctl never runs it)"]
    okfSkills["scaccogatto/okf-skills<br/>four skill folders, pinned commit"]
    ghRelease["v* or kmaudit-v* tag and GitHub Release<br/>wheel, sdist, SHA256SUMS"]
    repo[("docs/ and .okf/")]
    agentFiles[("CLAUDE.md, AGENTS.md")]
    consumer[("the consumer's apm.yml,<br/>.claude/ skills, agents, rules,<br/>hook script and settings.json hook,<br/>.mcp.json bundle (all from APM)")]
    agConsumer[("the consumer's .agents/<br/>skills, rules, hook script, hooks.json,<br/>mcp_config.json bundle and kmctl (from APM)")]
    provider["any model provider<br/>or OpenAI-compatible endpoint"]
    decider["decision endpoint<br/>(Jev or Clef), per-user audit.toml"]
    langsmith["LangSmith (optional)"]
    otlp["OTLP collector (optional):<br/>MLflow, Phoenix, Langfuse, LangSmith"]
    summary["job summary and<br/>pull request comment"]
    ovSync[".github/workflows/openviking-sync.yaml<br/>on a docs/ or .okf/ change on main"]
    ovBucket[("ov-sync bucket, JasperHG90/kmctl/ prefix,<br/>read into OpenViking")]

    consumer -- "SessionStart hook:<br/>kmctl briefing" --> briefing
    agConsumer -- "SessionStart hook:<br/>kmctl briefing --format antigravity" --> briefing
    writeDocs -- "new (doc), check" --> kmctlMcp
    gaps -- "candidates" --> kmctlMcp
    kmctlMcp --> concepts & docs & checks & reviewDue & supersede & mvPy & acceptPy & decisionsPy & candidatesPy & kinds
    candidatesPy -. "reads git history only" .-> repo
    mcpPy -- "runs the verbs" --> claimsPkg
    extract -- "claims_todo, claims_list" --> mcpPy
    extract -- "dispatches (Claude Code)" --> extractor
    extractor -- "claims_todo, claims_submit" --> mcpPy
    writeChecks -- "checks_todo, checks_list" --> mcpPy
    writeChecks -- "dispatches (Claude Code)" --> checkWriter
    checkWriter -- "checks_todo, checks_try, checks_submit" --> mcpPy
    judgePy -- "reads checks and claims,<br/>caches answers" --> claimsPkg
    judgePy -- "only a question switched on:<br/>{model, state, questions}" --> decider
    judgePy -. "only with LANGSMITH_TRACING=true" .-> langsmith

    app -- "main: before any verb" --> pinPy
    pinPy -- "Lock, kmctl_package,<br/>package_ref" --> pluginPy
    pinPy -. "reads apm.lock.yaml" .-> consumer & agConsumer
    app --> scaffold & checks & briefing & acceptPy & pluginPy & doctorPy & kmctlMcp
    checks -- "WORD_LIMIT, body_words" --> summaryPy
    summaryPy -. "git, for mv.py" .-> repo
    doctorPy -- "hook and MCP entries,<br/>lock reader" --> pluginPy
    doctorPy -- "hook_present, apm_okf_stop_present,<br/>mcp_present" --> antigravityPy
    doctorPy -. "reads only" .-> consumer & agConsumer
    briefing -- "skills_dir: names the package's skills" --> pluginPy
    briefing -- "ARCHITECTURE: the setup line" --> kinds
    concepts & reviewDue & supersede & acceptPy --> okf
    docs & supersede & acceptPy & mvPy --> concepts
    mvPy -- "link parsing" --> checks
    mvPy -- "git ls-files: mentions" --> summaryPy
    checks & docs & scaffold -- "generate, compare" --> docsIndex
    app -- "check --fix" --> docsIndex
    app -- "check --fix: section_index,<br/>check --base" --> checks
    app & kmctlMcp -- "check --fix --base:<br/>fix_decision_numbers" --> mvPy
    app & kmctlMcp -- "check --fix:<br/>fix_superseded" --> supersede
    mvPy -- "decision_renumbers" --> checks
    supersede -- "section_index" --> checks
    checks -- "write: .okf/SECTION/index.md" --> repo
    checks -. "git ls-tree BASE, git show FORK:record (--base)" .-> repo
    docsIndex & checks --> okf
    scaffold & concepts & docs & supersede -- "skeletons, status values" --> kinds
    kinds -- "ALLOWED_FIELDS" --> okf
    scaffold -- "first decision" --> concepts
    scaffold -- "harnesses_found:<br/>rules folders for the block" --> doctorPy
    scaffold & concepts & docs & supersede & mvPy & acceptPy -- "write" --> repo
    scaffold -- "write: CLAUDE.md /<br/>AGENTS.md block" --> agentFiles
    checks & okf -. "read" .-> repo
    docsIndex -- "write: docs/FOLDER/README.md" --> repo
    apmCli -- "write: skills, rules, hooks,<br/>MCP servers" --> agConsumer
    apmCli -- "git: SOURCE, path: packages/kmctl/apm,<br/>ref: vVERSION" --> apmPkg
    apmCli -- "write: skills, agents,<br/>rules with paths:" --> consumer
    apmPkg --> okfSkills
    rules -. "applyTo becomes paths:" .-> consumer

    ci -- "kmctl check" --> app
    agentPy -- "the task, then the pages in scope" --> prompts
    agentPy -. "git diff BASE...HEAD; pages whose<br/>sources name a changed file" .-> repo
    agentPy -- "only with a page in scope: one run,<br/>typed Report (checked, findings),<br/>citations sent back unless read or a search hit,<br/>under --timeout, each call under --call-timeout" --> provider
    agentPy -. "reads, never commits or pushes" .-> repo
    agentPy -- "write: --out" --> artifact
    agentPy -- "report.md" --> summary
    agentPy -. "only with OTEL_EXPORTER_OTLP_TRACES_ENDPOINT:<br/>run, model requests, tool calls" .-> otlp
    artifact -- "report.json, all publish<br/>gets from the audit job" --> publishPy
    publishPy -- "gh pr comment, then hide<br/>the previous one as outdated" --> summary
    suggestPy -- "accepted_text: the bytes<br/>kmctl accept writes" --> acceptPy
    suggestPy -- "one Commit suggestion per draft<br/>or unaccepted record the pull request adds" --> summary
    ci --> summary

    releaseYml -- "next version from the package's tags" --> nextVersion
    releaseYml -- "draft the package's notes" --> releaseNotes
    releaseYml -- "set: version, docs' install lines" --> releasePy
    releasePy -- "write: version,<br/>and its copies in the root apm.yml<br/>and the two sub-packages" --> apmPkg
    releasePy -- "write: kmctl_ref default vX.Y.Z" --> starter
    releaseYml -- "uv build --package, then check" --> wheelChecks
    releaseYml -- "commits it and the notes on release/TAG,<br/>gh pr create" --> apmPkg
    releaseYml -- "check-range on the version commit,<br/>then post audit, knowledge, prek, tests" --> releasePy
    ciYml -- "check-range on the pushed range;<br/>--notes and has-statuses on a release/ push" --> releasePy
    apmPkg -- "merged to main" --> releaseTag
    releaseTag -- "compare old and new" --> releasePy
    releaseTag -- "uv build --package, then check" --> wheelChecks
    repo -- "merged to main" --> ovSync
    ovSync -- "localstack lab-auth, then openviking-sync" --> ovBucket
    releaseTag -- "refuse without the notes file,<br/>tag after the build,<br/>gh release create --notes-file" --> ghRelease
    app -. "kmctl --version reads it<br/>through pyproject's regex source" .-> apmPkg
```

## The CLI

`packages/kmctl/src/kmctl/__init__.py` holds the Typer app and only parses, prints and sets
exit codes. Before any verb, `main` calls `pin.py`: when the project's
`apm.lock.yaml` pins another kmctl release, it runs that release through
`uvx` at the lock's commit with `KMCTL_PINNED=1` and exits with its code
(ADR 0026). For `kmctl briefing` it hands off only to a release uv has
cached, and the copy on PATH adds the newer-release line from
`kmctl/latest-release` in the user's cache folder, which a detached `python
-m kmctl.pin` refreshes once a day. Each verb calls one module:

| Verb | Module | Writes |
|---|---|---|
| `kmctl init` | `scaffold.py`, with `concepts.py` for the first decision, `docs_index.py` for the docs folder indexes and `doctor.py`'s `harnesses_found` for the rules folders the block names | `docs/README.md`, each docs folder's generated `README.md`, a starter `.okf/` with `summary.md` (ADR 0027), the kmctl block in `CLAUDE.md` and `AGENTS.md`, and decision "Keep project knowledge in an OKF bundle", written as a draft for the repository's author to accept; it keeps every file that exists except for that block, the decision's index entry (ADR 0011), and a generated docs folder index (ADR 0022). It writes no rules: those come with the package (ADR 0014), and no `.okf/log.md` (ADR 0066) |
| `kmctl check` | `checks.py`, with `docs_index.py`, `supersede.py` for `fix_superseded`, and `summary.py` for the summary's word limit (a warning); nothing checks that the summary is current (ADR 0069) | nothing; with `--fix`, first the superseded-by line under the title and the description prefix of each deprecated decision that names its replacement only at its end, then each generated docs folder `README.md` that is missing or out of date (ADR 0022) and each `.okf/` section `index.md`, one entry per concept from its front matter, with deprecated decisions under `## Superseded`; with `--fix --base`, first each decision record the branch added whose number the base took, moved by `mv.py` to the next number free on both sides; `--base` reads the base's decision file names with git, and each record that was stable where the branch split, to warn on a changed line (ADR 0071); with `--no-drafts`, the decision file names at the merge base, so only an added draft fails (ADR 0072); the decision records added since the merge base, or untracked or added since HEAD without `--base`, from `review_due.py`'s `added_files`, so only they are held to the length caps (ADR 0073) |
| `kmctl briefing` | `briefing.py` (it shows no due count, ADR 0070), with `kinds.py` for the architecture folder its setup line checks, and `plugin.py` for the skills it names, which the wheel carries as `kmctl/_skills/`, and for okf's four skills and two agents, whose absence at both scopes it reports in one line; the knowledge rules are in each harness's rules folder (`.claude/rules/`, `.agents/rules/`), not the briefing | nothing |
| `kmctl accept` | `accept.py` (`accepted_text` builds the text, which the action's suggest mode also posts), with `verified.py` for the person check and the entry, and `supersede.py` to find the record; `--by` defaults to the `gh api user` login | one `verified` entry naming the person, and `status: stable` for a draft (any other status stays); it accepts a draft, or an added record with another status whose `verified` names no person, and refuses one a person already accepted; only a person accepts, never CI (ADR 0068) |
| `claims_todo`, `claims_submit`, `claims_list` (MCP tools); `kmaudit claims list` | `verbs.py`, with `sections.py` (the section cutter and keys, reading front matter through its own `frontmatter.py`), `instructions.py`, `models.py` (the answer schema) and `store.py` | only the namespace's store under `.kmaudit/` and `.kmaudit/.gitignore` (`*`), never `.okf/` or `docs/`; no model call (ADR 0036) |
| `checks_todo`, `checks_try`, `checks_submit`, `checks_run`, `checks_list` (MCP tools); `kmaudit checks list` | `check_verbs.py`, with `steps.py` (the step DSL and runner), `anchors.py` and `lines.py` (what a claim names and the lines around it), `mutate.py` (the weak bar), `check_instructions.py` and `check_store.py` | only `.kmaudit/`: the namespace's store, and its `.gitignore` when missing; `checks_try` writes nothing; no model call; code and query steps load ast-grep-py and jmespath, which kmaudit installs (ADR 0038) |
| `judge` (MCP tool) | `judge.py`, with `settings.py` (the per-user `audit.toml`), `tracing.py` (opt-in LangSmith) and `check_store.py` for the state | only the `decisions` table in the namespace's store; the one model call kmaudit makes, off until a question is switched on; httpx with tenacity retries (ADR 0039) |
| `coverage` (MCP tool) | `coverage.py`, reading each stored check's last run from `check_store.py` and the code files from `steps.py` | nothing in a repository that has a store; it reads the namespace's store and the tracked files, and creates an empty store only when there is none (ADR 0042) |
| `kmaudit namespaces` | `namespaces.py` | nothing; it reads each store under `.kmaudit/`, and an old `.kmctl/audit.sqlite` as `.okf` |
| `kmaudit briefing` | `briefing.py`, with `check_verbs.py`'s `status_row` over a read-only store and `sections.py` to count pending sections | nothing; it opens each store read-only (SQLite may add its `-wal` and `-shm` files) and always exits 0 |
| `kmaudit ui` | `ui.py` (the server and the page's data), `ui.html` (the page), `feedback.py`, with `check_verbs.py` for each claim's status and `judge.py` for a second opinion | only the namespace's store: the `feedback`, `decisions` and `cache` tables (a second opinion on a claim caches the CLI help walk it reads lines from), and on each page load the `sections` table, which it refreshes as `claims_todo` does, deleting the claims, extractions and verdicts of a section that is gone; a server on 127.0.0.1 that answers only local Hosts and writes only JSON from its own Origin; a second opinion is the `judge` call, off until a question is switched on, and Rerun stale checks (`POST /api/rerun`) calls `check_verbs.run`, as `checks_run` does, writing what a rerun writes (ADR 0041) |
| `kmctl mcp` | `mcp_server.py`, an `MCPServer` from the `mcp` SDK imported only by this verb. Its tools are the bookkeeping the CLI left (ADR 0075): `new` (`concepts.py`, or `docs.py` with `docs_index.py` for a doc; a decision is a draft unless `draft` is false), `supersede` (`supersede.py`, with `checks.py` for the index), `mv` (`mv.py`), `check` (`checks.py`), `review_due` (`review_due.py`, ADR 0067), `schema` (`kinds.py`), `decisions` (`decisions.py`), `candidates` (`candidates.py`, reading git history, ADR 0047) and `accept` (`accept.py`) | what each module writes: a concept and its index entry; both decision records and the decisions index; a renamed concept and the links to it, listing other mentions (ADR 0034); the indexes with `fix`, and with `fix` and `base` the renumbered decision and the links to it; `accept` asks the person through an MCP elicitation resolver and writes `accept.py`'s text only on their Accept, refusing a client with no elicitation capability (ADR 0074), where the agent runs `kmctl accept` instead, only once the person said accept in chat; `supersede` requires a reason; the listing tools write nothing |
| `kmctl doctor` | `doctor.py`, with `plugin.py` for the hook, MCP entries and lock reader and `antigravity.py` for the hooks file | nothing; it reads `apm.yml`, `apm.lock.yaml` and the files it lists, the settings files, `.mcp.json`, `.agents/hooks.json`, `.agents/mcp_config.json`, agy's trust list and the opencode payload and plugin links, and runs only `uv tool run --offline --from apm-cli==0.39.3 apm --version` and, when an opencode install exists, `opencode --version`; `--online` fetches okf's MCP script URL |

The kmaudit rows above are a separate package, `packages/kmaudit/src/kmaudit/`,
which imports nothing from kmctl (ADR 0043); its paths are relative to it.
Agents reach these modules only through the MCP tools of `kmaudit mcp`
(`mcp_server.py`); kmaudit's CLI keeps `mcp`, `ui`, `namespaces`,
`briefing` and the two list commands, and answers a dropped verb with exit
2 and the tool that replaced it (ADR 0043). The claims flow: `claims_todo`
cuts each live concept into header sections, refreshes the store's
sections (dropping the claims of a section whose key moved or that is
gone) and hands out the pending ones with the extraction instructions. A
coding agent writes one verdict per sentence and passes them to
`claims_submit`, which validates them against `models.py` and stores
verdicts and claims; `claims_list` and `kmaudit claims list` read them
back. The store's schema moves by ordered steps in `PRAGMA user_version`
(ADR 0036). The checks tools turn stored claims into checks:
`checks_todo` hands out each claim with its anchors and lines,
`checks_submit` runs and mutation-tests each check and refuses a weak one,
and `checks_run` reruns a check when the files it reads change or its last
run was skipped, and every check with `all` (ADR 0038). The `judge` tool
builds a state from the store and asks a decision model, when the person
switched that question on (ADR 0039). `kmaudit ui` serves a local page
where a person gives claims and checks a thumbs up or down, a note and
their own verdict, and reruns stale checks; open feedback comes back with
the next todo (ADR 0041). Its code view and the `coverage` tool show which
lines of code the checks matched (ADR 0042). The whole pipeline, with its
limits, is [the audit pipeline](audit-pipeline.md).

`kinds.py` holds the one table of document kinds: each kind's front matter
fields, its status values and its `##` sections. The `new` and `supersede`
tools and `kmctl init` take their skeletons, the manifesto's sections and
the status they write from it, and the `schema` tool returns a JSON Schema
built from it, so the schema is what kmctl writes.

`okf.py` is the one reader of OKF front matter. `checks.py`, `concepts.py`,
`docs_index.py`, `review_due.py`, `summary.py`,
`supersede.py` and `accept.py` read fields through it; kmaudit has its own
reader, `frontmatter.py`.
`kinds.py` names each kind's fields itself and cites `okf.py`'s
`ALLOWED_FIELDS` for where each comes from, and `packages/kmctl/tests/test_schema.py` checks
that every field in the schema it builds is allowed, so the fields kmctl uses
are the ones the OKF v0.2 spec defines plus `checked` (I4, ADR 0006,
ADR 0027).

## The package and its install

The package lives in `packages/kmctl/apm/`, beside kmctl's code (ADR 0045);
paths below are relative to it. The skills live in `.apm/`, the knowledge rules in
`claude/.apm/instructions/` (copied to `antigravity/.apm/instructions/`), and
`apm.yml` names the package, carries the one release version and pins
okf's four skill folders, `scaccogatto/okf-skills/skills/{okf,validate,backfill,visualize}`,
at one commit (ADR 0014, ADR 0079). `.apm/agents/` also holds copies of
okf's two agents, `bundle-weaver.md` and `event-analyzer.md`, at that
commit, since APM installs no agent file of another repository's that does
not end in `.agent.md`. A consumer names it in `apm.yml` as
`{git: SOURCE, path: packages/kmctl/apm, ref: v<cli version>}` (`path: apm`
for v0.12.2 and older), the ref of the CLI it
runs, and doctor says when the two differ, giving the whole entry, path and
ref, for this CLI (ADR 0001, ADR 0021, ADR 0045). `plugin.py` and `doctor.py`
recognise kmctl's entry and its sub-packages under either path. The wheel carries `.apm/skills/`, for the
briefing.

- **Three packages in one folder** (ADR 0020). `packages/kmctl/apm/` holds what both
  harnesses get: the skills and okf's agents, okf's skill
  folders and okf's MCP server
  `bundle` under `dependencies.mcp` (an `sh` launcher that runs
  `okf_mcp.py` at the pinned commit for the nearest `.okf/`), and kmctl's
  own server `kmctl`, which `uvx` runs from kmctl's git URL at the
  package's release tag, `#subdirectory=packages/kmctl`, as `kmctl mcp`;
  `scripts/release.py set` moves that tag, and `doctor.py` checks it per
  harness (ADR 0074). It depends on
  its `claude/` and `antigravity/`, each with its own `targets:`, which
  hold that harness's rules, its hook script `kmctl-briefing.sh` at the
  sub-package's root, and its `hooks.json`. APM writes and records all of
  it.
- **One hook of kmctl's own.** Each harness's sub-package ships one
  SessionStart hook, `sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"`, whose
  path APM rewrites for each target (APM 0.39 refuses an inline shell
  command it cannot trace to a file). The script runs `kmctl briefing`
  (for Antigravity, `--format antigravity`) and exits 0 even when kmctl is
  missing or fails (I1, ADR 0070). The briefing is whatever the CLI prints, so upgrading the
  CLI updates it, and it has a fixed budget (I3, ADR 0002). No sub-package
  ships a Stop hook (ADR 0075).
- **Rules as instructions.** Each rule is
  `claude/.apm/instructions/NAME.instructions.md` with an `applyTo:`,
  which APM writes into `.claude/rules/NAME.md` as `paths:`.
  `scripts/sync_antigravity_rules.py` writes the Antigravity copies, with
  `**/` globs joined by escaped commas, which APM turns into the one
  `globs:` string agy reads.
- **The same folder is a Hermes plugin** (ADR 0091).
  `packages/kmctl/apm/plugin.yaml` and `packages/kmctl/apm/__init__.py` let
  `hermes plugins install` install the folder. The plugin runs
  `kmctl briefing` into a new session's system prompt when the session's
  folder has an `.okf/` in it or above it, and registers the two skills in
  `.apm/skills/`. It brings no MCP servers and no rules.
- **kmctl tidies nothing.** kmctl changes nothing APM installs, so
  `apm audit --ci` passes on a clean install. `kmctl doctor` and the
  briefing report what is missing or left from an APM 0.33.0 install (the
  inline hook, okf's Stop handler in `.agents/hooks.json`) and point at
  the one-time switch in `docs/how-to/upgrade-from-v0-18-to-v1-0.md`
  (ADR 0079). kmctl writes no agents into Antigravity.
- **Skills route; kmctl writes.** `write-docs` calls the `new` tool of
  `kmctl mcp`, and `decision-gaps` its `candidates` tool, so the file
  structure always comes from kmctl's library.
- **The audit reads only.** In CI, `action/agent.py` rereads the pages
  a pull request may have outdated with its own read-only tools, and nothing
  it changes is committed (I2, ADR 0005, ADR 0060).
- **Claims come from a subagent.** kmaudit's own APM package,
  `packages/kmaudit/apm/`, holds the `extract-claims` and `write-checks`
  skills and declares the kmaudit MCP server (`uvx` running `kmaudit mcp`
  from the package's own release tag); its Claude-only sub-package
  `packages/kmaudit/apm/claude/` holds the agents (ADR 0043). The
  `extract-claims` skill reads the pending files from the `claims_todo`
  tool and dispatches the `kmaudit-claims-extractor` agent per batch. The
  agent has Read, Grep, Glob and the `claims_todo` and `claims_submit` MCP
  tools, no shell, and returns a short summary, so the main session sees no
  claim (ADR 0036, ADR 0037). The `write-checks` skill and its
  `kmaudit-check-writer` agent do the same for checks, trying each draft
  with `checks_try` before `checks_submit` (ADR 0038). Antigravity gets no
  agents, so there the skills do each batch themselves with the same tools.

## The action

`action.yml` is a composite action with six modes. Only checks installs
kmctl, from the action's own checkout; suggest adds that same kmctl to
`agent.py`'s environment with `uv run --with`. A pull request audit runs three
jobs: previous, audit, publish (ADR 0060, ADR 0061), and a separate
`pull_request` workflow runs pending.

- **checks** (the default) runs `action/knowledge-ci.sh`: `kmctl check`
  alone into the job summary, failing when it fails. It runs no review due
  (ADR 0070), but still fetches the full history and the base branch, which
  `kmctl check --base` reads. On a ready pull request it passes
  `--no-drafts --base origin/BASE`, so only a draft decision the pull
  request adds fails, decided by file at `git merge-base HEAD BASE`; when git
  cannot find that commit, kmctl refuses rather than check every draft
  (ADR 0072). A record it adds with another status but no `verified` entry
  naming a person fails too (check `unaccepted`, `verified.py`'s
  `by_person`); a rename is not an add. Drafts pass on a draft pull request
  and a push.
- **audit** (opt-in) runs `action/agent.py run` with
  `uv run --no-config --script`: one standalone PydanticAI script that does
  not import kmctl (ADR 0017), with one job (ADR 0060). It runs on a
  `workflow_dispatch` or an `issue_comment` with the `base` and `head`
  inputs from the previous job (ADR 0061, ADR 0076), or on a `pull_request`
  from the same repository, where a
  fork's or Dependabot's pull request is skipped with a notice; any other
  event is refused. With `--base origin/BASE`, it lists every page
  under `.okf/` and `docs/` whose `sources` name a file changed since the
  merge base (`git diff BASE...HEAD`; a folder source matches as a prefix,
  URL sources are skipped): every concept kind and docs page, drafts
  included, but not deprecated or superseded decisions, the log or
  `index.md` pages. With none, it writes an empty report and never calls
  the model. Otherwise it hands the model `action/prompt.md`, which ships
  with the action and carries the draft rules (ADR 0068), followed by the pages in scope with their status and
  changed files, and the diff of those files, cut at 20,000 characters a file
  and 100,000 in all. With `--previous`, it adds the previous report's findings
  by id and the pages changed since its commit; the output validator sends
  back a report that leaves an earlier finding unanswered or raises a new
  one on an unchanged page, and one that covers a page outside the scope
  without an `added_because` saying why the change affects it, and `--head` records the pull request's head
  commit for the next run. `model` names any PydanticAI provider, or with `base_url`
  any OpenAI-compatible endpoint. With `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`
  set it traces the run, its model requests and tool calls over OTLP/HTTP to
  that collector, with `OTEL_EXPORTER_OTLP_HEADERS` for its headers (ADR 0065). Its tools are `read_file`, `search_files`
  and `list_files`, which refuse any path outside the repository; it has no
  shell. It returns a typed report, writes `report.json`, `report.md`,
  `transcript.json` and `history/` (every earlier report on the pull
  request) to the `agent-report` artifact and `report.md` to the job
  summary. It never commits or pushes (I2), and it refuses to start
  when a GitHub token is reachable (`GH_TOKEN` or `GITHUB_TOKEN` set, or
  checkout's credentials in git config, which `read_file` could reach).
  setup-uv's cache is off, so nothing the agent wrote outlives its job but
  the artifact.
- **pending** runs on each push to a pull request, in a workflow with only
  `statuses: write`: `action/agent.py status SHA pending` marks the commit
  status `audit` pending on the pull request's head, telling people to
  comment `/audit`, with a Details link to the knowledge-audit workflow's Run
  workflow button. A repository requires `audit` in its branch rules; a
  dispatched or commented run's own check run does not count for a pull
  request, a commit status does.
- **previous** runs in a job of its own before the audit, with `GH_TOKEN`,
  `pull-requests: read` and `actions: read`. On a dispatch, a
  `pull_request` or an `issue_comment` it resolves the pull request with
  `action/agent.py previous --resolve SHA`, refusing one that is closed, a
  draft, from a fork, or whose head is not SHA: the dispatch's commit or the
  event's head. A comment's run sits on the default branch, so it passes an
  empty SHA, compares no head, and the audit job checks out the `head`
  output (ADR 0076). It sets the `pr`, `base` and `head` outputs. On a
  `pull_request` event a draft or a fork gets a notice and no outputs, and
  it passes, so the audit job, gated on `head`, skips. The audit runs
  `agent.py` from the action's or the workflow's own commit, with `--repo`
  on the pull request's checkout, so no code from the pull request runs in
  a job that holds the key or can mint an OIDC token. Then it follows the audit comment's
  run link, downloads that run's report and hands it to the audit job as
  the `previous-report` artifact; on a gh failure it hands nothing and
  passes, so the audit starts fresh.
- **publish** runs in a separate job on a fresh runner, with `GH_TOKEN`,
  `pull-requests: write` and `statuses: write`. Given `head` and
  `audit_result`, it settles the `audit` status: success when the audit ran,
  failure when it did not. It downloads the artifact and runs
  `action/agent.py publish REPORT --pr N`: when a finding is at or above
  `min_severity` (default low), or when an earlier audit comment exists, it
  posts a new comment marked with `title` and hides the previous audit
  comment as outdated (ADR 0062); with nothing at the threshold and no
  earlier comment it posts nothing. With no artifact it posts
  nothing and passes.
- **suggest** runs on each push to a pull request, in a job of its own with
  `pull-requests: write`, after a full-history checkout without stored
  credentials. `action/agent.py suggest --pr N --base origin/BASE --head SHA`
  reads the pull request's decision records with git, never runs them, and
  for each draft it adds (or each draft on the base whose status line the
  diff shows), and each record it adds with another status but no
  `verified` entry naming a person (`accept.py`'s `needs_accept`), posts a
  review comment whose suggestion holds
  `kmctl.accept.accepted_text` for `human:<author login>`, quoting the
  record's Decision sentence or, for an older record, its description, and
  linking the file at the head. A per-file marker keeps a push from
  reposting while the comment is current; an outdated one is posted again.
  An added draft whose lines the diff does not show gets a file comment
  naming `kmctl accept`. A draft that is not filled in gets a comment naming
  what is missing, and each decision record the pull request adds whose
  number the base took gets one file comment saying how to renumber it.
  A fork's or a bot's pull
  request gets a notice and nothing (ADR 0072).

## Releases

`packages/kmctl/apm/apm.yml` holds the one version, and `scripts/release.py set` copies
it into the root, Claude and Antigravity `apm.yml` files;
`packages/kmctl/pyproject.toml` reads it from `apm/apm.yml`, inside the package folder, with
hatchling's `regex` version source, so `kmctl --version`, the package tag a
consumer's `apm.yml` names and a build from a download with no `.git` agree
(ADR 0012, ADR 0014).

The repository is a uv workspace (ADR 0044). The root `pyproject.toml`
installs nothing (`[tool.uv] package = false`) and lists `packages/kmctl`
and `packages/kmaudit` as members, with one `uv.lock`; `uv run pytest` at
the root runs `tests/` (the repository's own files: workflows, release
scripts, rules and skills) and both packages' tests.
`packages/kmctl/hatch_build.py` puts the skills, agents and rules from
`packages/kmctl/apm/` in the wheel, and the sdist carries the same folders. Releases
after v0.12.2 install from `#subdirectory=packages/kmctl`; the action
installs that folder of its own checkout.

kmaudit releases on its own: its version is the `version:` of its APM
package, `packages/kmaudit/apm/apm.yml`, which its pyproject reads with the
same regex (ADR 0045), its tags are `kmaudit-vX.Y.Z`, and every release
script takes `--package kmctl|kmaudit` (ADR 0012).

- `.github/workflows/release.yml` runs by hand for one package. It works out the version with
  `scripts/next_release_version.py` from that package's tags, refuses a real run off `main` or a tag
  that exists, applies the bump and runs prek, `kmctl check` and the tests on
  the bumped tree (in dry runs too), and builds and checks the wheel
  with `scripts/check_wheel.py` and `scripts/smoke_wheel.py`. A real run
  commits `scripts/release.py set` (the version in `packages/kmctl/apm/apm.yml` and its
  copies in the root `apm.yml`, `packages/kmctl/apm/claude/apm.yml` and
  `packages/kmctl/apm/antigravity/apm.yml`, and in the Hermes `plugin.yaml`; the nine install lines in kmctl's README and the docs, the opencode shim's install hint, the APM how-to's
  pin, and `kmctl_ref`'s default in `copier.yml`; for kmaudit, its `apm.yml` and
  the install lines in its README and `docs/reference/kmaudit-commands.md`) on `release/TAG`, for kmctl with this repository's
  `.mcp.json` and `apm.lock.yaml` from an `apm install` rerun after it, and opens the version pull
  request. A notes job, in dry runs too, drafts the package's notes with
  `scripts/release_notes.py`, whose Upgrade section gives the standard steps and
  links `docs/how-to/upgrade-from-vA-B-to-vX-Y.md` when a new minor or major
  version has that migration guide; the version pull request commits them as
  `.github/release-notes/TAG.md` with a `Drafted-From` trailer and carries
  them as its body.
- GitHub starts no workflow for a pull request `GITHUB_TOKEN` opens, so
  `release.yml` posts the four statuses main's ruleset requires (`audit`,
  `knowledge`, `prek`, `tests`) on the version commit itself, once its tree
  is the one the checks passed on and `scripts/release.py check-range` says
  the commit only raises one package's version: what `set` writes, for
  kmctl the files `apm install` rewrites, and the tag's notes file
  (ADR 0081). `.github/workflows/ci.yml` starts with a decide job: on a
  push to `main` whose range passes the same check (a version pull
  request's merge) every job skips; on a synchronize push to `release/TAG`
  whose range only edits TAG's notes file, from a commit carrying the four
  statuses (`has-statuses`), every job skips and a statuses job posts them
  on the new head, and `.github/workflows/knowledge-audit-pending.yml`
  leaves `audit` alone. Anything else gets full CI, except that a changes
  job runs `dorny/paths-filter` and the kmaudit test job runs only when a
  path its tests read changed (`packages/kmaudit/`, the workspace's
  `pyproject.toml` and `uv.lock`, `ci.yml`, kmaudit's command reference and
  ADR 0043), and the kmctl test job unless every changed file is kmaudit's
  code (its `src/`, `tests/` or `LICENSE`); the three scans of the whole
  tree that read kmaudit's code too live in `tests/test_repo_scans.py`, which
  the ungated repo job runs. The required `tests` check passes a skipped
  kmctl or kmaudit only when that job succeeded and said nothing changed.
- `.github/workflows/release-tag.yml` runs when a push to `main` changes
  `packages/kmctl/apm/apm.yml` or `packages/kmaudit/apm/apm.yml`, once per package. It reads the commit before the push with
  `scripts/release.py manifest`, which reads the package's `apm.yml` alone
  (for kmctl, `apm/apm.yml` on a commit from before ADR 0045), so an old
  commit whose apm.yml copies disagree still has a version to compare and a
  lowered version still fails. When `scripts/release.py compare` says the
  version went up, it refuses when `.github/release-notes/TAG.md` is missing
  or blank, warns about the package's commits that landed after the notes
  were drafted, builds and checks, then pushes the tag and publishes the
  GitHub Release with the wheel, the sdist, `SHA256SUMS` and that notes file
  as its body; only a kmctl release is Latest. Nothing goes to PyPI.
- The tag is also a release of kmctl-starter, the copier template in
  `copier.yml` and `starter/` (ADR 0025): `uvx copier copy
  gh:JasperHG90/kmctl` renders the newest tag, whose `kmctl_ref` default is
  that release. `packages/kmctl/tests/test_starter.py` renders it, and bootstraps a
  generated project from a `file://` clone of the tree.

## OpenViking sync

`.github/workflows/openviking-sync.yaml` copies `docs/` and `.okf/` into the
`JasperHG90/kmctl/` prefix of the lab's ov-sync bucket, which OpenViking
reads, so agents searching OpenViking find kmctl's current knowledge. It runs
on a push to `main` that changes either folder, or by hand, never on a pull
request. Two actions from JasperHG90/localstack do the work: `lab-auth` joins
the lab tailnet and logs in to Vault as `kmctl-openviking-sync`, a role that
accepts only this file on `main`, and `openviking-sync` uploads what changed.
Its `push-manifest` input is on, so the lab also turns each push that changes
`.okf/` Markdown into OpenViking memories.

## Depicts

- Invariants: I1 (the SessionStart hook kmctl writes never blocks), I2 (nothing
  the action's audit changes is committed or pushed), I3 (the hook prints `kmctl briefing`),
  I4 (`okf.py` reads OKF fields for every module).
- Verbs: `kmctl init`, `kmctl check`, `kmctl briefing` (and `--format antigravity`), `kmctl accept`, `kmctl mcp`,
  `kmctl doctor`; the tools of `kmctl mcp`: `new`, `accept`, `supersede`,
  `mv`, `check`, `review_due`, `schema`, `decisions` and
  `candidates`; kmaudit's `kmaudit mcp`, `kmaudit ui`,
  `kmaudit claims list`, `kmaudit checks list`, `kmaudit namespaces` and
  `kmaudit briefing`.
- Modules: `packages/kmctl/src/kmctl/__init__.py`, `scaffold.py`, `checks.py`,
  `briefing.py`, `review_due.py`, `concepts.py`,
  `docs.py`, `docs_index.py`, `supersede.py`, `candidates.py` (the changes since the newest decision, ADR 0047), `mv.py`, `accept.py`, `verified.py`, `mcp_server.py` (kmctl's MCP server, ADR 0074), `decisions.py` (the decision list its `decisions` tool returns), `summary.py` (the
  summary's path and word limit), `packages/kmctl/src/kmctl/plugin.py` (the hook and MCP
  entries, the lock reader, okf's skill and agent names), `packages/kmctl/src/kmctl/antigravity.py` (the readers of `.agents/hooks.json`),
  `packages/kmctl/src/kmctl/doctor.py` (the install checks), `packages/kmctl/src/kmctl/pin.py` (the
  hand-off to the lock's pin and the newer-release line),
  `okf.py`, `kinds.py`; `packages/kmaudit/src/kmaudit/` (`cli.py`, `namespaces.py`, `briefing.py`,
  `verbs.py`, `sections.py`, `instructions.py`, `models.py`, `store.py`,
  `steps.py`, `mutate.py`, `anchors.py`, `lines.py`,
  `check_instructions.py`, `check_store.py`, `check_verbs.py`,
  `judge.py`, `settings.py`, `tracing.py`, `frontmatter.py`); `packages/kmctl/apm/.apm/skills/` (write-docs and
  decision-gaps), `packages/kmctl/apm/.apm/agents/` (okf's bundle-weaver
  and event-analyzer), `packages/kmctl/apm/claude/kmctl-briefing.sh`,
  `packages/kmctl/apm/antigravity/kmctl-briefing.sh`, `packages/kmctl/apm/plugin.yaml` and
  `packages/kmctl/apm/__init__.py` (the Hermes plugin), `packages/kmaudit/apm/.apm/skills/extract-claims/`
  and `packages/kmaudit/apm/claude/.apm/agents/kmaudit-claims-extractor.md`, `packages/kmaudit/apm/.apm/skills/write-checks/`
  and `packages/kmaudit/apm/claude/.apm/agents/kmaudit-check-writer.md`, `packages/kmaudit/src/kmaudit/mcp_server.py`,
  `packages/kmctl/apm/claude/.apm/instructions/`,
  `packages/kmctl/apm/antigravity/.apm/instructions/`; `action.yml`,
  `action/knowledge-ci.sh`, `action/agent.py` (run, previous, status and publish), `action/prompt.md` (the one
  task); `.github/workflows/knowledge-audit.yml`.
- Releases: `.github/workflows/release.yml`, `.github/workflows/release-tag.yml`,
  `.github/workflows/ci.yml` (its decide and statuses jobs),
  `.github/workflows/knowledge-audit-pending.yml` (its decide step),
  `scripts/release.py`, `scripts/next_release_version.py`,
  `scripts/release_notes.py`, `.github/release-notes/`,
  `scripts/check_wheel.py`, `scripts/smoke_wheel.py`, `packages/kmctl/apm/apm.yml`,
  `packages/kmaudit/apm/apm.yml`,
  `copier.yml` and `starter/`.
- OpenViking sync: `.github/workflows/openviking-sync.yaml`.
- APM: `packages/kmctl/apm/apm.yml` and its pinned okf skill folders; the
  consumer's `apm.yml`, `.claude/settings.json`, `.mcp.json` and
  `.agents/`.
