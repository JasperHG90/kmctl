---
type: verdict
title: 'Verdict: apm-039-compat plan-reviewer round 4'
description: 'plan-reviewer verdict for round 4 of apm-039-compat: fail.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-02T09:27:55+00:00'
slug: apm-039-compat
pass: plan-reviewer
round: 4
body_schema: verdict/1
---

## Summary

Fail on one finding. p7 is resolved: copier.yml and test_starter.py are in O2's touches and P2 names the template, the starter how-to is in O3, and starter/justfile.jinja is in O4. Removing the verb is carried out almost completely. One design gap is left (p8): with tidy and the apm-hooks check gone, and the old hook form still accepted, doctor can no longer see an install that missed the one-time switch. The approach holds.

## Checked

- Whether rerunning `kmctl init` does what `update` did, minus tidy. It does. `update` in `packages/kmctl/src/kmctl/__init__.py:207-231` is `scaffold(path)` followed by `_report_init(result, as_json, tidy(path))`, and `init` runs the same `scaffold`. The only thing lost is `tidy` (plugin.py:544): okf's Stop handler, `.agents/plugins/kmctl/` and the OpenCode leftovers from the patch verb. The switch page covers the last two by hand (eval r10). The first is covered by deleting the lockfile, except that nothing detects it when a user skips that step (p8).
- Every live site that names `kmctl update`, `tidy`, `drop_apm_okf_stop` or `apm-hooks`, against the touches of O1 to O4. src/ (`__init__`, plugin, antigravity, doctor, briefing), apm instructions, starter justfile and README, the docs pages, packages/kmctl/README.md, the manifesto, architecture/overview.md, cli-version-floor.md, and every test that names them (test_init, test_docs, test_apm_package, helpers, test_starter, test_cli, test_briefing, test_network_retry, test_release_docs) are each in some outcome's touches.
- Spikes 3 to 7 were settled in earlier rounds and are unchanged.

## Findings

- p1, p2, p3, p4, p5, p6: still resolved.
- p7: resolved. copier.yml and test_starter.py are in O2, and the starter how-to is in O3.
- p8: open, blocking. Doctor cannot see an install that missed the one-time switch (see the front matter).

## Notes

For the builder, not blocking:

- `.claude/rules/okf-bundle.md:46` ("`kmctl update` writes one") is in no outcome's touches, and eval r11's grep over `.claude/rules` will catch it. `.okf/summary.md:32` also names `kmctl update` and is in no touches; r11 does not grep it, but the summary duty applies.
- O4's checked-by asks for a draft decision record that supersedes ADR 0075's verb list, but its touches have no `new:.okf/decisions/...` entry. Other accepted ADRs also name `kmctl update` (0011, 0014, 0020, 0022, 0027, 0051). They stay as history. ADR 0014 and 0020/0021 may want a Corrections line next to the ones O3 already plans.
- Eval r7's behaviour still says "kmctl update and kmctl doctor then pass". After O4 that should be `kmctl init`, and helpers.py's install helper (which returns update's output) changes the same way.
- O4's checked-by grep ("only in the switch doc, release notes and accepted decision records") would also hit `.okf/log.md`, `.okf/proposals/` and `.okf/prototypes/` results, which are history. Eval r11's narrower path list is the one to use.
- The apm-hooks check also caught a `.agents/hooks.json` that is not a JSON object. Whether any other check still covers that is for the builder to decide.
