<!-- kmctl writes this index from the pages in this folder: run kmctl check --fix to update it, do not edit it by hand. -->
# How-to guides

- [Accept or drop draft decisions before review](accept-or-drop-draft-decisions-before-review.md): Have your agent list the draft decision records on your branch, say yes or no to each, and mark the pull request ready once none is left.
- [Decide whether a choice needs a decision record](decide-whether-a-choice-needs-a-decision-record.md): Check a choice against the decision bar before you or your agent write a decision record, and fix an accepted record without rewriting it.
- [Find unrecorded decisions](find-unrecorded-decisions.md): Ask your agent which changes in your git history made a decision with no record, read its report, and record the ones you choose.
- [Install kmctl with APM](install-kmctl-with-apm.md): Add kmctl's APM package to apm.yml, install it with APM, then run kmctl init.
- [Install the plugin and the CI action](install-the-plugin-and-the-ci-action.md): Add kmctl's skills, rules, session hook and MCP server for Claude Code or Antigravity with APM, and the GitHub Action, with the opt-in audit.
- [Keep decision numbers unique](keep-decision-numbers-unique.md): Renumber a decision record whose number another branch took, and turn on the GitHub setting that keeps a duplicate number off main.
- [Start a repository with kmctl-starter](start-a-repository-with-kmctl-starter.md): Start a new repository from kmctl's copier template, keep it current with just upgrade, and move a project made from the old kmctl-starter repository.
- [Upgrade from v0.18 to v1.0](upgrade-from-v0-18-to-v1-0.md): Move a repository on kmctl v0.18 to v1.0: the install, the CLI verbs that left, and the CI workflows that need changes.
- [Upgrade from v1.0 to v2.0](upgrade-from-v1-0-to-v2-0.md): Switch a kmctl v1.0 install made with APM 0.33.0 to APM 0.39.3 once: uninstall with the old APM, install with the new, then run kmctl init; six skills are gone.
- [Upgrade from v2.0 to v2.1](upgrade-from-v2-0-to-v2-1.md): kmctl v2.1.0 drops handoffs: move what is worth keeping from .okf/handoffs/ into a practice or proposal, delete the folder, then upgrade as usual.
