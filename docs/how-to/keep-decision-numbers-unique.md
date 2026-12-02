---
description: "Renumber a decision record whose number another branch took, and turn on the GitHub setting that keeps a duplicate number off main."
stale_after: 2027-03-02
sources:
  - resource: "packages/kmctl/src/kmctl/mv.py"
  - resource: "packages/kmctl/src/kmctl/checks.py"
---

# Keep decision numbers unique

kmctl's `new` tool gives a decision record the next free number on your
branch. Two branches open at the same time both take that number, and git
merges the two files without a conflict because their names differ. This
page shows how to renumber your record when that happens, and how to set up
GitHub so a duplicate number can never reach main.

## Before you start

- kmctl's CI action runs on your pull requests. On a pull request it passes
  `--base origin/BASE` to `kmctl check`, which fails when your branch added
  a decision number the base branch has since given to another record
  ([Install the plugin and the CI action](install-the-plugin-and-the-ci-action.md)).
- You can change the branch protection or rulesets of the repository on
  GitHub, which needs the admin role.

## Steps

1. When the check fails on a number clash, the action's `suggest` job
   also comments on the record, naming the record on main that holds the
   number and the number to move to. Fix it from a checkout of your branch,
   with the CLI or your coding agent.

   With the CLI, fetch main and run one command:

   ```sh
   git fetch origin
   kmctl check --fix --base origin/main
   ```

   It moves your record to the next number free on both your branch and
   main, rewrites its `ADR NNNN` title and heading and every link to it, and
   prints `fixed PATH` for each file it changed. Then it prints
   `left  FILE:LINE  TEXT` for each line that still says the old number, id
   or file name, such as an `ADR NNNN` in a code comment, which it cannot
   rewrite; change each one that means your record. It works before and
   after you merge main into your branch, and leaves out the lines main
   holds as they are. Commit the files it names and the lines you changed.

   With your coding agent, ask it "Renumber this to NNNN", with the number
   from the comment. kmctl's briefing tells it to run kmctl's `check` tool
   with fix and base, or `mv` to the number you name if it differs.

   It moves a record only when it can tell which one is yours. When two
   records new on your branch share a number, or you leave out `--base`,
   it changes nothing and the finding names the `mv` call to run yourself.

2. Turn on **Require branches to be up to date before merging** for main.
   Without it, two pull requests can both pass the check against an older
   main, both merge, and leave two records with one number on main.

   - With a branch protection rule: open **Settings**, then **Branches**,
     and edit the rule for main. Tick **Require status checks to pass
     before merging**, then **Require branches to be up to date before
     merging**, and add the job that runs kmctl's action to the required
     checks.
   - With a ruleset: open **Settings**, then **Rules**, then **Rulesets**,
     and edit the ruleset that targets main. Tick **Require status checks
     to pass**, then **Require branches to be up to date before merging**,
     and add the same job.

   Now a pull request opened before another one merged has to bring main
   in first. That runs the check again, which fails until you renumber with
   step 1.

   A merge queue does the same job without asking each author to update
   their branch: GitHub merges one pull request at a time and runs the
   required checks against the latest main first.

## Check it worked

- `kmctl check --base origin/main` exits 0 on your branch.
- On a pull request that is behind main, GitHub shows "This branch is out
  of date with the base branch" and the merge button stays disabled until
  you update the branch.
