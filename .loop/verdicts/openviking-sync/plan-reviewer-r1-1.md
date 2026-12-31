---
type: verdict
title: 'Verdict: openviking-sync plan-reviewer round 1'
description: 'plan-reviewer verdict for round 1 of openviking-sync: pass.'
tags:
- verdict
- plan
generated:
  by: claude-opus/5.5
  at: '2026-12-05T08:18:23+00:00'
slug: openviking-sync
pass: plan-reviewer
round: 1
body_schema: verdict/1
---

## Summary

No risk found that could break this plan. The plan copies loop-engineering-harness's workflow, and its two localstack actions at 92cc297 work as the plan assumes. The one thing outside the repo, the Vault role and the `ci-kmctl-openviking-sync` credential role, is the operator's onboarding, and the plan already says the first run waits on it.

## Checked

- Pin: 92cc297a39e4737323022727c1698b68212de264 is localstack main's head today (compare against main is identical). localstack's openviking-sync workflow ran green on push at that commit on 2026-12-04 (run 47289554840). It calls its local `./.github/actions/lab-auth` and `./.github/actions/openviking-sync`, so that run tested the same action code the plan pins.
- lab-auth at 92cc297: `tailscale-client-id` defaults to empty, and the action then reads the job's OIDC subject and picks the Tailscale identity itself. kmctl's knowledge-audit.yml already joins the lab this way with no Tailscale inputs, so dropping the harness's explicit client id is safe.
- openviking-sync at 92cc297: its default folders are `docs` and `.okf`, it writes to the `$GITHUB_REPOSITORY` prefix (`JasperHG90/kmctl/`), and the credential role defaults to `ci-<the Vault login role>`. It needs no extra inputs. sync.py lists files with `git ls-files`, so the default shallow checkout is enough.
- The `lab` environment already accepts runs on main's ref: knowledge-audit's comment-triggered runs mint OIDC tokens there.
- Eval: r2 names the `openviking-sync.yaml` id of `test_every_action_is_pinned_by_commit_sha`, which the build has to add to the parametrize list. The test's regex wants `# main, YYYY-MM-DD`, not the harness's `# main@2026-11-18`, so the copy has to change the comment. The row will catch it if it doesn't, so this is a build detail, not a plan risk.
- 2.0 facts: one problem, one goal and one behaviour outcome, and they match the prose. O1 can ship alone, has no needs, and its touches cover the one new file. The eval's test file change is a build detail, not a change in scope.

## Findings

None.

## Notes

The Vault role `kmctl-openviking-sync` must allow ov_sync, and its SeaweedFS/identity-token role `ci-kmctl-openviking-sync` must exist. Both are outside this repo, per the operator.
