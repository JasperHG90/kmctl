#!/usr/bin/env python3
"""Spike kmctl-decision-bar risk 1: relabel the 30 hidden decisions of
.okf/prototypes/decision-gaps under the new bar's second clause
("no code or lint already enforces it").

Each positive unit gets three judgements (written by Claude Opus 5.5 from
each ADR's description and the repo's tests, not by the operator):

  before  - a gate (test, lint, kmctl check, pre-commit hook) that existed
            before the unit already enforced the choice. Checked here
            mechanically too: a unit whose files outside .okf/ and .loop/
            are empty only records a choice made elsewhere (ADR 0030's case,
            excluded from the 30); every other unit had to change code,
            so the choice was not in place before it.
  whole   - the record's whole choice is what one lint or test expresses,
            so under the bar it belongs in that check and needs no record
            ("use arrow functions" shape). The site is a test at HEAD.
  part    - some of the choice is code-level detail a test at HEAD pins,
            but the rest (why, the rejected option) no check carries.

Relabelled under the bar = before or whole. Threshold: the risk does not
hold when fewer than a third (10 of 30) are relabelled. Exit 0 then.
Also printed, outside the threshold: how many choices are kmctl product
behaviour rather than how the team builds software (the bar's first
clause), since a narrow reading of that clause is a different risk.
"""
import json, re, sys
from pathlib import Path

repo = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
units = [json.loads(l) for l in (repo / ".okf/prototypes/decision-gaps/results/units.jsonl").open()]

# adr -> (whole_site or None, part_site or None, kind, reason)
# kind: "build" = changes how the team builds/ships/runs the project;
#       "product" = what kmctl does for its users.
L = {
 "0010": (None, None, "build", "CI audit runner and provider choice; workflow, no check forbids another runner"),
 "0011": (None, "packages/kmctl/tests/test_init.py", "product", "what kmctl init writes; tests pin the files, not why rules over briefing-only"),
 "0012": (None, "tests/scripts/test_release.py::test_version_source_is_the_apm_package", "build", "release through CI, one version source; tests pin the version source, not no-PyPI or the CI route"),
 "0013": (None, None, "build", "add APM as a second install route; superseded by 0014"),
 "0014": (None, "tests/test_repo_apm.py", "build", "APM the only install route; tests pin the manifest, not the reasons"),
 "0015": (None, "packages/kmctl/tests/test_antigravity.py", "product", "Antigravity install split between APM and a plugin folder"),
 "0016": (None, "packages/kmctl/tests/test_antigravity.py", "product", "where Antigravity rules live; code deletes APM copies"),
 "0017": (None, None, "build", "replace Hermes audit with a PydanticAI script; architecture"),
 "0018": (None, None, "product", "kmctl runs okf's Stop check for Antigravity; workaround choice"),
 "0019": (None, "packages/kmctl/tests/test_plugin.py", "product", "what plugin remove does"),
 "0020": (None, "packages/kmctl/tests/test_apm_package.py", "build", "APM ships hooks/MCP/rules, kmctl patches the rest"),
 "0021": (None, "packages/kmctl/tests/test_plugin_patch.py", "product", "plugin verbs give way to apm + kmctl plugin patch"),
 "0022": (None, "packages/kmctl/tests/test_docs_frontmatter.py::test_check_fix_writes_folder_index", "build", "docs/ front matter and generated indexes; kmctl check enforces the index part, not why docs/ is not a bundle"),
 "0023": (None, "packages/kmctl/tests/test_verify.py", "product", "kmctl verify records a person's check; agent runs it only on confirmation is held by instructions"),
 "0024": (None, "packages/kmctl/tests/test_opencode.py", "product", "OpenCode install split"),
 "0025": (None, "packages/kmctl/tests/test_starter.py", "build", "starter template lives in this repo and shares release tags"),
 "0026": (None, "packages/kmctl/tests/test_pin.py", "product", "kmctl on PATH runs the pinned release"),
 "0027": (None, "packages/kmctl/tests/test_summary.py::test_word_limit_fails_with_strict", "build", "bundle opens with a summary kept in step; 500-word cap is checked, the summary itself is a structure choice"),
 "0028": (None, None, "product", "ship a PostToolUse summary nudge; reversed by 0029"),
 "0029": (None, "packages/kmctl/tests/test_apm_package.py", "product", "drop the nudge again; the reversal is the point"),
 "0031": (None, "packages/kmctl/tests/test_decision_accept.py", "build", "a decision record may be draft until accepted; how the team keeps records"),
 "0032": (None, "packages/kmctl/tests/test_review_due.py", "product", "review due decides by commit order so squash merges keep verification"),
 "0033": ("packages/kmctl/tests/test_check.py::test_link_check_okf_links_inside_bundle", None, "build", "the choice IS a lint: kmctl check fails on a missing link inside .okf/ (before: okf validator only warned)"),
 "0034": (None, "packages/kmctl/tests/test_mv.py", "product", "a kmctl mv verb; a feature"),
 "0035": (None, "tests/scripts/test_hermes_triage.py", "build", "repo answers and triages issues with Hermes actions"),
 "0036": (None, None, "product", "claims extracted by the coding agent's model, CLI makes no model call"),
 "0037": (None, None, "build", "agents held by instructions because Antigravity cannot limit a shell: explicitly not enforceable by code"),
 "0038": (None, None, "product", "checks as step data from a DSL; audit since moved to kmaudit"),
 "0039": (None, None, "product", "optional decision model, off by default"),
 "0040": (None, None, "product", "guard hook plus several audit details; the guard is gone (kmaudit test_cli_slim)"),
 "0041": (None, None, "product", "local review page and feedback loop"),
 "0042": (None, None, "product", "what code coverage counts"),
 "0043": (None, None, "build", "audit becomes its own package kmaudit over MCP"),
 "0044": (None, "tests/test_workspace_layout.py", "build", "uv workspace, kmctl under packages/; layout tests pin it, not why"),
 "0045": (None, "tests/test_workspace_layout.py::test_each_member_reads_its_version_from_its_apm_package", "build", "each package keeps its APM package and version"),
}

def site_exists(site):
    path, _, fn = site.partition("::")
    p = repo / path
    if not p.exists():
        return False
    return not fn or re.search(rf"^def {re.escape(fn)}\b", p.read_text(), re.M) is not None

pos = [u for u in units if u["adds_decisions"] and u["adds_decisions"] != ["0030"]]
assert len(pos) == 30, len(pos)
before = whole = part = product = 0
bad = []
for u in pos:
    code_files = [f for _, f in u["files"] if not f.startswith((".okf/", ".loop/"))]
    if not code_files:
        before += 1  # records a choice already in place
    adrs = u["adds_decisions"]
    ws = [L[a][0] for a in adrs if L[a][0]]
    ps = [L[a][1] for a in adrs if L[a][1]]
    kinds = {L[a][2] for a in adrs}
    for s in ws + ps:
        if not site_exists(s):
            bad.append(s)
    # a unit with several ADRs is relabelled only if every ADR is
    is_whole = all(L[a][0] for a in adrs)
    is_part = not is_whole and any(L[a][0] or L[a][1] for a in adrs)
    whole += is_whole; part += is_part
    is_product = kinds == {"product"}
    product += is_product
    tag = "WHOLE" if is_whole else "part " if is_part else "none "
    print(f"{u['sha'][:8]} {','.join(adrs):<30} {tag} code_files={len(code_files):<3} kind={'/'.join(sorted(kinds)):<13} {'; '.join(L[a][3] for a in adrs)[:110]}")

relabelled = before + whole
print()
print(f"positives: {len(pos)}")
print(f"enforced before the unit (unit changed no code outside .okf/.loop): {before}")
print(f"whole choice is one lint/test at HEAD: {whole}")
print(f"relabelled 'not a decision' under clause 2: {relabelled}/30")
print(f"partly pinned by a test at HEAD (still a decision: the why is in no check): {part}/30")
print(f"no test pins any of it: {30 - whole - part}/30")
print(f"clause 1 side note: units whose choices are all kmctl product behaviour: {product}/30")
if bad:
    print("missing enforcing sites:", bad); sys.exit(2)
sys.exit(0 if relabelled < 10 else 1)
