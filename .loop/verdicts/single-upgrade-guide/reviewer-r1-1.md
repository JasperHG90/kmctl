---
type: verdict
title: 'Verdict: single-upgrade-guide reviewer round 1'
description: 'reviewer verdict for round 1 of single-upgrade-guide: fail.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-03T10:59:27+00:00'
slug: single-upgrade-guide
pass: reviewer
round: 1
body_schema: verdict/1
---

## Summary

Most of the merged guide is right, and the rest of the change is sound. The links, doctor's SWITCH_PAGE, the notes, the deleted files and the v0.18 wording in the other docs are all correct. Two things block. First, the starter route skips `kmctl init`, because v0.18's `upgrade` recipe body is the one that runs, and it has no init (f1). Second, the hand-delete list is labelled as being for repositories before v0.18, but v0.18 writes those files itself (f2). One instruction from the old v0.18 guide was lost (MCP approval, f3), and the verb table is missing `kmctl update` (f4).

## Checked

- Read the staged diff (`git diff --cached HEAD`) and the new guide in full. Compared it with the three old guides at HEAD and with v1.0.0's starter/justfile.jinja, copier.yml, action.yml, packages/kmctl/apm/apm.yml, doctor.py and the CLI commands in __init__.py. Also compared it with v0.18.0's starter justfile, copier.yml, __init__.py, plugin.py, opencode.py, antigravity.py and scaffold.py.
- Step order for other repositories: handoffs, CLI, 0.33.0 uninstall, put the entry back and install with 0.39.3, init, action, verbs, audit. Sound, and it matches the deleted v2.0 guide's switch.
- Step order for a starter project: right up to `just upgrade`, which does not run init (f1).
- Claims checked against v1.0.0: the verbs (init, check, briefing, accept, doctor, mcp) match the CLI. The audit guard refuses a schedule, and a workflow_dispatch without base (action.yml lines 221-238). The removed inputs and `summary` are absent from v1.0.0's action.yml. copier.yml pins apm_version 0.39.3 with when: false, adds pr_audit, and has no opencode harness choice. `check --base` exists, and keep-decision-numbers-unique.md exists at the tag.
- Anchors: #coming-from-before-v018 matches its heading, but the heading itself is wrong (f2). #in-a-project-made-from-the-starter matches. install-the-plugin-and-the-ci-action.md has '### 5. Optional: turn on the audit', so #5-optional-turn-on-the-audit resolves.
- The other edited docs: install-kmctl-with-apm.md, install-the-plugin-and-the-ci-action.md, start-a-repository-with-kmctl-starter.md and commands.md (claude.hook, antigravity.hook) all now say "v0.18 or older". `git grep` finds no leftover "v1.0.0 or older", "kmctl 2.0", "v2.0" or "v2.1" in docs, the package README, src, action.yml, the starter or the architecture page.
- Eval rows: r1 tests check the 0.33.0 uninstall, the 0.39.3 install, no 0.33.0 install, init present, the verb set taken from the live `--help`, the dropped skills and the handoff deletion. Its 'never kmctl update' check only catches a code-block line, which is weak but adequate. r2 globs docs/how-to and runs git grep with exclusions, and doctor's tests assert the new path. r3 parses the notes' links and globs v2.*.md. Each test fails when its row's fails_when holds.
- Ran `uv run pytest tests/test_upgrade_guide.py tests/test_skills.py tests/test_handoffs_gone.py packages/kmctl/tests/test_doctor.py -q`: 113 passed, 2 deselected. `kmctl check`: all checks passed. Per the briefing, I did not re-run the full stamp (green at 7202d86a).
- Checklist test-output-colour: yes. `_cli_verbs` strips ANSI codes before matching, and the guide tests pass under FORCE_COLOR=1 and under NO_COLOR=1 TERM=dumb COLUMNS=40.
- Checklist doctor-reads-install (draft): yes. In plugin.py the diff changes only the SWITCH_PAGE string, a link inside SWITCH_FIX's text. Doctor reads and parses the same files as before, and the change touches no read or write path (doctor.py and antigravity.py are unchanged). The briefing named workflow-input-injection, but round 1 printed doctor-reads-install instead. The diff touches no workflow either way.
- Checklist cleanup-outside-tmp: yes. The new and edited tests delete nothing: they read files, run git grep and invoke the CLI runner.

## Findings

- f1: v0.18's justfile `upgrade` recipe (v0.18.0:starter/justfile.jinja lines 78-80) is `uvx copier update --defaults --data kmctl_ref={{ref}}` then `just kmctl install`. v1.0.0's justfile comment ('Run `just` again ... so the second step reads the rewritten justfile') confirms that only the second `just` call reads the new file, so `init` never runs. v0.18's block (scaffold.py lines 63-72) then stays, naming handoffs and CLI verbs v1.0.0 removed. Blocking.
- f2: v0.18 writes the OpenCode and Antigravity plugin files itself (v0.18.0 plugin.py line 35, opencode.py, antigravity.py line 32), so the "before v0.18" label misleads exactly the readers this guide is for. The fix touches the heading and two anchors in other files. Blocking.
- f3: The approval note from the old guide's step 2 was lost. Not blocking: one sentence fixes it.
- f4: The verb table is missing `kmctl update`. Not blocking.

## Notes

v1.0.0's copier.yml lists only claude and antigravity under harnesses. A v0.18 starter project that answered opencode may hit a copier validation error at `just upgrade`. I did not reproduce this, and none of the old guides covered it, so it is not a finding. It may still be worth one line next to the f2 fix.
