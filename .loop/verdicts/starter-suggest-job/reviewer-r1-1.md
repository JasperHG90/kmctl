---
type: verdict
title: 'Verdict: starter-suggest-job reviewer round 1'
description: 'reviewer verdict for round 1 of starter-suggest-job: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-03T08:24:57+00:00'
slug: starter-suggest-job
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

The rendered project matches what the action and kmctl do at v1.0.0. That covers the suggest job's shape and permissions, ready_for_review, the install job, the kmctl-check hook with --fix, and the README's accept, renumber and require-check steps. A project made before this change updates without a conflict: I checked this against the real pre-change template, not only the test's synthetic one. One defect blocks. The suggest job is pinned to kmctl_ref without a version gate, and the template still allows and documents pins older than v1.0.0. At those pins the action refuses mode suggest, so the job fails on every pull request (f1). Two small doc gaps do not block (f2, f3).

## Checked

- Diff against HEAD, and every changed file read in full: ci.yml.jinja, .pre-commit-config.yaml.jinja, README.md.jinja, test_starter.py (the new tests and the fixtures they use), and the six doc pages.
- Gates: I ran `uv run pytest packages/kmctl/tests/test_starter.py -q`: 78 passed, 2 deselected. With `-m integration`: 2 passed. That covers the bootstrap from this tree, `prek run --all-files` with the kmctl-check hook resolved from the local clone, and `just check-install` clean on a fresh clone and failing on a committed skill edit. Per the briefing, I did not run a full `loopctl gate stamp`; the stamp is 920154a2.
- The suggest job against action.yml and the CI how-to: it matches the how-to's snippet exactly, with an `if` on pull_request, contents read and pull-requests write, fetch-depth 0, and persist-credentials false. The ready_for_review comment matches action.yml (suggest skips draft pull requests, and fail-when-ready reruns on ready).
- The install job: the step-level `hashFiles('apm.lock.yaml')` gate makes it a no-op before bootstrap. After that it installs uv and rust-just 1.59.0, as kmctl's own CI does, and runs `just check-install`, whose only dependency is `_merged` then `install-frozen`. That is right for a fresh project. The integration test shows a clean clone stays clean.
- The hook: `.pre-commit-hooks.yaml` defines kmctl-check (`entry: kmctl check`, `additional_dependencies: ./packages/kmctl`), and `--fix` is supported.
- The README against keep-decision-numbers-unique.md: `git fetch origin` plus `kmctl check --fix --base origin/main` or "Renumber this to NNNN", and requiring the check with up-to-date branches, both match. The MCP accept dialog matches mcp_server.py.
- Real upgrade, by hand: I cloned the repo, tagged main (the real pre-change template) v1.0.0, and committed this tree's starter/ and copier.yml as v1.0.1. I rendered from v1.0.0 and appended my own hook and CI step and job at the end of each file. `copier update --vcs-ref v1.0.1` left no unmerged files, kept my content, and added suggest, install, the kmctl hook and the README section.
- Rows: r1 asserts the trigger types, the job order, the `if`, the permissions and the exact steps. r2 asserts repos[0] equal to the kmctl entry and the anchor before the generic hooks; the grep covers the how-to. r3 checks every phrase, and /audit per pr_audit in both directions. r5: the ref-move test asserts the rev, the own hook, and the pin before knowledge. The pre-change test asserts no conflict, the new jobs, and the own content kept. r6 asserts the checkout, the gated steps and `just check-install`; the grep covers "private". r4 passed by my own run.
- Checklist test-output-colour (draft): yes. None of the new tests in test_starter.py matches CLI help or error text; they parse rendered files.
- Checklist workflow-input-injection (draft): yes. The new run: lines in ci.yml.jinja (`uv tool install rust-just==1.59.0`, `just check-install`) hold no `${{ }}`; `hashFiles` appears only in `if:`.
- Checklist cleanup-outside-tmp (draft): yes. The new tests write only under tmp_path (the old-template clone, the renders), and copier runs as the existing tests already run it.
- Old pins: `git show v0.18.0:action.yml` has the mode case `checks | audit | publish` and exits 1 otherwise. No tag before v1.0.0 has suggest in action.yml.

## Findings

- f1: the suggest job needs a version gate like the one apm.yml.jinja and justfile.jinja already use (`kmctl_release`). Render the suggest job, and the README bullets that depend on it, only for kmctl_ref v1.0.0 or later, and add a render test at an old ref such as OLD_REF v0.13.0. The other fix is to raise copier.yml's kmctl_ref minimum and its help text, but the how-to's "newer or older" upgrade promise argues against that. The pr_audit workflows have the same flaw already (mode pending is unknown before v1.0.0); fix them in the same gate, since the repo's rules ask that a pre-existing issue be fixed by whoever finds it.
- f2: add one line to the README telling the user to run `uvx prek@0.5.5 install` to run the hooks on each commit, or say only `just lint` and CI run them.
- f3: add `.pre-commit-config.yaml` to the list of anchored files in "Keep a project current".

## Notes

The pre-change upgrade test builds its old template by removing the new blocks from the new template. That leaves the three new comment lines above `pull_request:` and the new header comment in place, so it is not quite the real old file. My manual run against the real main template shows the same clean merge, so I am not raising it as a finding.
