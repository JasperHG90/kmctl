---
type: verdict
title: 'Verdict: single-upgrade-guide reviewer round 2'
description: 'reviewer verdict for round 2 of single-upgrade-guide: pass.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-03T11:10:34+00:00'
slug: single-upgrade-guide
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

All four round-1 findings are fixed, and the fixes break nothing they touch. I read the starter route from start to finish as a v0.18 starter user would, and it now holds against both tags. The guide's tests pass.

## Checked

- f1: v0.18.0:starter/justfile.jinja `upgrade` runs `uvx copier update ...` then `just kmctl install`, with no init. v1.0.0:starter/justfile.jinja has `init: {{kmctl}} init`, and `{{kmctl}}` is built from the rewritten kmctl_ref, so `just init` after `just upgrade v1.0.0` runs v1.0.0's `kmctl init`. The guide explains why (lines 163-166). tests/test_upgrade_guide.py:40 asserts the `just upgrade v1.0.0\njust init\n` sequence.
- f2: the heading is now "Remove what kmctl v0.18 and older wrote" (line 212). Its anchor `#remove-what-kmctl-v018-and-older-wrote` is used at guide line 96, docs/how-to/install-kmctl-with-apm.md:198 and packages/kmctl/README.md:237, and `git grep` finds no `coming-from` left. Step 3 sends readers to the hand-delete list (lines 95-97) before the starter redirect (lines 99-101). That means a starter user deletes the files before `git commit -am`, which stages those tracked deletions.
- f3: the approval note is at the end of step 5 (lines 134-139) and names APM 0.39.3. `uvx --from apm-cli==0.39.3 apm approve --help` shows that `--pending` exists and that `apm approve PACKAGES` takes package names, so the instruction works. The starter section points to it (lines 166-168).
- f4: the table has the row `kmctl update` -> `kmctl init` (line 178).
- OpenCode line: v0.18.0's copier.yml offers `opencode` as a harness choice and v1.0.0's does not, so the advice to delete it from `.copier-answers.yml` is right. `git commit -am` commits that edit together with the restored `apm.yml` state.
- Starter route, read end to end: step 1 handoffs, step 2 CLI, step 3 uninstall with 0.33.0 and the hand-delete, then the starter section: restore `apm.yml`, drop opencode, commit, `just upgrade v1.0.0` (the second `just` reads the new justfile, whose apm is 0.39.3 per copier.yml's `apm_version`), `just init`, then steps 7 and 8. Sound.
- `uv run pytest tests/test_upgrade_guide.py -q`: 5 passed. `kmctl check` in the worktree: all checks passed. As the briefing asked, I did not re-run the full stamp (green at d9ec71c3).
- Checklist test-output-colour: yes. The round-2 change adds only string checks on the guide text. The one CLI read, `_cli_verbs` at tests/test_upgrade_guide.py:26, still strips ANSI codes before it matches.
- Checklist doctor-reads-install (draft): yes. Round 2 did not touch plugin.py or doctor.py. The only change in the whole diff is the SWITCH_PAGE string, which now names the merged guide, and that path exists.
- Checklist cleanup-outside-tmp: yes. tests/test_upgrade_guide.py reads files and calls the CLI runner. It deletes nothing.

## Findings

- f1: resolved. See Checked. `just init` follows `just upgrade v1.0.0` (line 158), and a test asserts it.
- f2: resolved. The heading, both outside anchors and the order in step 3 are all fixed.
- f3: resolved. The note is at the end of step 5 with APM 0.39.3.
- f4: resolved. The row is at line 178.

## Notes

Two small points, neither a finding. First, a starter project whose only harness was `opencode` ends up with an empty list after the deletion, and copier's validator stops with "Pick at least one harness." That message is clear enough, but the line could say to put `claude` in its place. Second, the starter section says `just init` refreshes the block in `AGENTS.md`, while step 5 names both `CLAUDE.md` and `AGENTS.md`. Both are true for a starter, which links CLAUDE.md to AGENTS.md.
