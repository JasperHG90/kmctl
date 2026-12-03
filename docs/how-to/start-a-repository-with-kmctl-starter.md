---
description: "Start a new repository from kmctl's copier template, keep it current with just upgrade, and move a project made from the old kmctl-starter repository."
verified:
  - by: human:jasper
    at: 2026-11-27T20:44:03Z
  - by: human:jasper
    at: 2026-11-29T10:15:20Z
---

# Start a repository with kmctl-starter

kmctl-starter is a [copier](https://copier.readthedocs.io/) template for a
new repository that keeps its knowledge with kmctl: user docs in `docs/`, a
knowledge bundle for people and agents in `.okf/`, and kmctl's skills, rules
and session briefing installed for your agent harness through
[APM](https://github.com/microsoft/apm) (Agent Package Manager). It sets up no
language; add your language's tooling on top.

The template lives in the kmctl repository: `copier.yml` at its root, the
files in `starter/`. Copier takes the template's versions from kmctl's
release tags, so each kmctl release is also a template release, and its
`kmctl_ref` default is that release.

## Generate a project

Needs [uv](https://docs.astral.sh/uv/) and [just](https://just.systems/).

```
uvx copier copy gh:JasperHG90/kmctl my-project
cd my-project
git init
just bootstrap
```

Use copier rather than GitHub's "Use this template" button: the button
copies the whole kmctl repository.

copier asks:

| Question | Becomes |
|---|---|
| `project_name` | The name in `apm.yml` and the README. |
| `project_description` | The first line of the README and `AGENTS.md`. |
| `codeowners` | `.github/CODEOWNERS`, the reviewers of every change. |
| `harnesses` | Claude Code, Antigravity, or both: the targets in `apm.yml`. |
| `adversarial_review` | Yes by default. Adds the adversarial-reviews rule to `AGENTS.md`: when the agent finishes a task, it hands the work to a separate reviewer and fixes what it confirms. For Claude Code it also adds the `adversarial-reviewer` agent from [jasperhg90/skills](https://github.com/JasperHG90/skills) to `apm.yml`. Antigravity has no agent APM can install, so there the rule uses a general sub-agent. |
| `pr_audit` | Asked only when `kmctl_ref` is v1.0.0 or later, whose action has the audit's modes. No by default. Yes adds `.github/workflows/knowledge-audit.yml`: when a pull request is marked ready for review, or a member comments `/audit` on it, a model rereads the `.okf/` and `docs/` pages whose `sources` the pull request changed and posts one comment on which still hold. The Actions form (`gh workflow run knowledge-audit.yml --ref BRANCH -f pr=NUMBER`) is the fallback. Findings never fail its check; a closed, draft, fork or out-of-date pull request does, so you can mark `audit` a required check. A pull request that changes no such file calls no model. Add the model's key as the `AUDIT_API_KEY` secret; until then the audit fails and says so. |
| `audit_model` | Asked only with `pr_audit`. The model name the endpoint serves; by default `deepseek-v4.1-flash`. |
| `audit_base_url` | Asked only with `pr_audit`. The endpoint's OpenAI-compatible base URL, such as `https://api.openai.com/v1` or `https://openrouter.ai/api/v1`; by default Ollama Cloud's `https://ollama.com/v1`. `AUDIT_API_KEY` holds its key. |
| `kmctl_ref` | The kmctl release tag, by default the release the template comes from, used for the package in `apm.yml`, the kmctl the justfile runs and the CI checks, so all three match. v0.4.0 or later (the first release kmctl's package installs from with APM). A branch is refused. |
| `apm_version` | The APM version the justfile runs through `uvx`: 0.39.3 in this release. It is not asked or stored, so each `just upgrade` takes the version the new template pins; `--data apm_version=X` overrides it for one run. |

## What a generated project holds

| File | What it does |
|---|---|
| `apm.yml` | APM's manifest, with kmctl's package at `kmctl_ref`, the reviewer agent if you chose it, and the harnesses as targets. Commit `apm.lock.yaml` after the first install. |
| `justfile` | `bootstrap` (the three below), `kmctl` (install the CLI on your PATH unless one as new as the pin is there, then fetch the pin: the kmctl on PATH runs each project's pinned release, so one install serves every project), `install` (`apm install` for `apm.yml`'s targets), `init` (`kmctl init`: `docs/`, `.okf/` and kmctl's block in `AGENTS.md`), `upgrade` (move to another kmctl release, reinstall, then `kmctl init`), plus `install-frozen` (exactly what the lock records), `check-install` (`install-frozen`, then fail if `git status --porcelain` shows a change, such as a committed hand edit to an installed skill; run it on a clean checkout, since the install overwrites an uncommitted edit without a word), `lock`, `outdated`, `check` (`kmctl check` and `kmctl doctor`), `lint` (the pre-commit hooks) and `hooks` (install them as a git hook, so they run on each commit). The recipes run APM and kmctl at the pinned versions through `uvx`. |
| `AGENTS.md` | The project's name and description, and the adversarial-reviews rule if you chose it. `just init` adds kmctl's section on where knowledge lives, and writes `CLAUDE.md`, which imports `AGENTS.md` for Claude Code; Antigravity reads `AGENTS.md` directly. |
| `.github/workflows/ci.yml` | Four jobs, run on each push and when a pull request is marked ready for review: the pre-commit hooks; `suggest`, which comments on each decision record a pull request adds (a Commit suggestion that accepts a filled-in draft, what an unfilled draft is missing, or how to renumber one whose number `main` took; left out at a `kmctl_ref` before v1.0.0, whose action has no `suggest` mode); `install`, which runs `just check-install` once `apm.lock.yaml` is committed; and kmctl's checks (`kmctl check` fails the job on a broken bundle, and on a ready pull request on a draft decision it adds, and writes its report to the job summary). Add your own steps and jobs at the end, below the `knowledge` job's pin. |
| `.github/workflows/knowledge-audit.yml` | Only with `pr_audit`. The job that resolves the pull request and fetches the last report, the audit, and the job that posts its comment and settles the `audit` commit status, all at `kmctl_ref`. |
| `.github/workflows/knowledge-audit-pending.yml` | Only with `pr_audit`. Marks the `audit` commit status pending on each push to a pull request that is not a draft, with a Details link to run the audit; mark `audit` a required check in your branch rules. |
| `.github/CODEOWNERS` | The owners you named. |
| `.pre-commit-config.yaml` | kmctl's `kmctl-check` hook at `kmctl_ref`, with `--fix`, which rewrites the generated `docs/` and `.okf/` indexes, then generic hooks: whitespace, line endings, YAML, TOML and JSON syntax, merge markers, large files, private keys. They skip the agent files APM installs (`.agents/`, `.claude/agents/`, `rules/` and `skills/`), which `apm install` writes again. Run with `just lint` ([prek](https://github.com/j178/prek)). Add your own hooks at the end, after the generic ones. |
| `.gitignore` | APM's package cache, `apm_modules/`, and common clutter: `.DS_Store` and `Thumbs.db`, editor folders, Python and Node caches and environments, and `.env`. |
| `.copier-answers.yml` | Your answers, so `uvx copier update` can bring in a newer template. |

## Keep a project current

Run `just upgrade vX.Y.Z` on a clean tree to move to another kmctl release,
newer or older. It runs `uvx copier update --defaults --data
kmctl_ref=vX.Y.Z`, which brings in the newest template and rewrites
`apm.yml`, the justfile, CI and `.copier-answers.yml` for that pin, then
`just kmctl install init`, which refreshes kmctl's block in `AGENTS.md`.
Commit the changes, `apm.lock.yaml` among them. A project on kmctl v0.18
or older, installed with APM 0.33.0, switches once by hand first:
[Upgrade from v0.18 to v1.0](upgrade-from-v0-18-to-v1-0.md).

Add your own CI steps and jobs, APM dependencies and `mcp:` servers below
the comment that follows each pin in `ci.yml`, `apm.yml`,
`.pre-commit-config.yaml` and, with `pr_audit`, `knowledge-audit.yml`. copier merges the new pin into your file, and git calls content added directly below the
pin's line a conflict. When copier does leave a conflict, `just upgrade`
names the files and stops before the install: keep your changes and the new
ref, with your content below the comment, `git add` the files, then run
`just kmctl install`. A project made from a template without that comment
conflicts once, on the upgrade that brings it in; `just kmctl`,
`just install` and `just install-frozen` refuse to run while git holds
unmerged files, so that upgrade stops too.

The template always follows the newest kmctl release, while `kmctl_ref`
picks the CLI and package. A new kmctl release is a new template version
even when the template did not change; `uvx copier update` then changes
only `_commit` in `.copier-answers.yml`, a one-line change to commit.

Releases before v0.6.0 have no template, so copier cannot render from them.

## Move a project made from kmctl-starter

Until v0.6.0 the template lived in its own repository, JasperHG90/kmctl-starter,
now archived. A project made from it records `_src_path:
gh:JasperHG90/kmctl-starter` in `.copier-answers.yml`, and a `_commit` from
that repository. Move it once, on a clean tree.

If `_commit` is older than v0.3.0, kmctl-starter's last release, update to
that first:

```
uvx copier update --defaults --skip-answered --vcs-ref v0.3.0
```

Then point the answers at kmctl, at v0.6.0, the first release with the
template:

```
sed -i -e 's|^_src_path: .*|_src_path: gh:JasperHG90/kmctl|' \
  -e 's|^_commit: .*|_commit: v0.6.0|' .copier-answers.yml
git commit -am "Take the starter template from kmctl"
```

v0.6.0's template is kmctl-starter v0.3.0's plus one change. Make that
change by hand: add these lines to `.pre-commit-config.yaml`, above
`repos:`, so the hooks leave the agent files APM
installs as they are:

```
# APM writes the agent files below, and apm install writes them again, so
# the hooks leave them as installed.
exclude: ^(\.agents/|\.claude/(agents|rules|skills)/)
```

From here `just upgrade` and `uvx copier update --defaults --skip-answered`
work as above, and keep your own changes to the files the template writes.
Change `_commit` along with `_src_path`: with only `_src_path` changed,
copier looks up v0.3.0 in kmctl, finds kmctl's own v0.3.0 tag, which has no
template, and leaves conflicts.
