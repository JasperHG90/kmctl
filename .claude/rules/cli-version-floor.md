---
paths: ["packages/kmctl/apm/**", "packages/kmctl/src/kmctl/**", "packages/kmctl/pyproject.toml", ".github/workflows/**"]
---

# The package matches the CLI

kmctl's skills and knowledge rules ship in its APM package,
`packages/kmctl/apm/` (`apm/` in releases up to v0.12.2, ADR 0045). The user adds its `apm.yml` entry at the tag of the CLI's own
version, `ref: v<cli version>`, runs `apm install`, then `kmctl init` in a
repository, so the package and the CLI match (ADR 0001, ADR 0014, ADR 0079).
The one hook kmctl's package ships, a script APM deploys, never blocks
(ADR 0070, invariant I1 in `.okf/manifesto.md`).

<constraint name="the-package-is-installed-at-the-cli-tag">
WHY: a package at another tag than the CLI calls verbs the CLI may lack.

Docs and skills install the package only with the `apm.yml` entry
`{git, path: packages/kmctl/apm, ref: v<cli version>}`, `apm install`, then
`kmctl init`, as the install section of kmctl's README
(`packages/kmctl/README.md`) gives them. A move from
a release up to v0.12.2 to a later one changes `path: apm` to
`path: packages/kmctl/apm` as well as the ref.
</constraint>

<constraint name="the-hook-survives-a-missing-cli">
WHY: a SessionStart hook that fails on a missing `kmctl` breaks every
session start without telling the user why.

The hook script (`kmctl-briefing.sh` in each harness's sub-package) checks
that `kmctl` is on PATH before calling it. When it is missing or fails, the
script prints how to install or upgrade `kmctl` (Antigravity's prints `{}`)
and exits 0.
</constraint>

<constraint name="skills-name-only-shipped-verbs">
WHY: a skill that calls a verb the user's CLI lacks fails mid-task, after
the agent has already done work.

Every `kmctl` verb, MCP tool and option a skill or the hook names exists in
the release that ships them. A change that makes a skill use a new verb or
tool adds it in the same change.
</constraint>
