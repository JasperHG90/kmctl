<!-- kmctl writes this index from the pages in this folder: run kmctl check --fix to update it, do not edit it by hand. -->
# How-to guides

- [Accept or drop draft decisions before review](accept-or-drop-draft-decisions-before-review.md): Have your agent list the draft decision records on your branch, say yes or no to each, and mark the pull request ready once none is left.
- [Decide whether a choice needs a decision record](decide-whether-a-choice-needs-a-decision-record.md): Check a choice against the decision bar before you or your agent write a decision record, and fix an accepted record without rewriting it.
- [Find unrecorded decisions](find-unrecorded-decisions.md): Ask your agent which changes in your git history made a decision with no record, read its report, and record the ones you choose.
- [Install kmctl in Hermes](install-kmctl-in-hermes.md): Install kmctl's briefing and skills in Hermes Agent with hermes plugins install, connect the MCP servers, upgrade and remove it.
- [Install kmctl in opencode](install-kmctl-in-opencode.md): Install kmctl's skills, agents, MCP servers and briefing into opencode from a kmctl checkout, and check it with kmctl doctor.
- [Install kmctl with APM](install-kmctl-with-apm.md): Add kmctl's APM package to apm.yml, install it with APM, then run kmctl init.
- [Install the plugin and the CI action](install-the-plugin-and-the-ci-action.md): Add kmctl's skills, rules, session hook and MCP server for Claude Code or Antigravity with APM, and the GitHub Action, with the opt-in audit.
- [Keep decision numbers unique](keep-decision-numbers-unique.md): Renumber a decision record whose number another branch took, and turn on the GitHub setting that keeps a duplicate number off main.
- [Start a repository with kmctl-starter](start-a-repository-with-kmctl-starter.md): Start a new repository from kmctl's copier template, keep it current with just upgrade, and move a project made from the old kmctl-starter repository.
- [Upgrade from v0.18 to v1.0](upgrade-from-v0-18-to-v1-0.md): Move a repository on kmctl v0.18 to v1.0: switch the install from APM 0.33.0 to 0.39.3, replace the CLI verbs that left, drop handoffs, and change a workflow that runs the audit.
- [Upgrade from v1.3 to v1.4](upgrade-from-v1-3-to-v1-4.md): Move a repository on kmctl v1.3 to v1.4: upgrade, run kmctl check --fix once, and commit its rewrite of the decisions index and superseded records on its own.
