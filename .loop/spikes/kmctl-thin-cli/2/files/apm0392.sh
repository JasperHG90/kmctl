#!/usr/bin/env bash
# Spike kmctl-thin-cli: does APM 0.39.2 close the two Antigravity gaps kmctl
# plugin patch fills (ADR 0020): no agents for agy (microsoft/apm#2990), and
# okf's Stop handler written with a path from the repository root, which agy
# (running hooks in .agents/) cannot run? Also: what else changes from 0.33.0
# (okf-skills for Claude, apm audit --ci), and does today's patch still work.
# Installs kmctl's released package v0.18.0 from GitHub into a scratch repo.
# Exits 0 only when both gaps are closed (the risk does not hold).
set -u
TREE=$PWD
apm() { uvx --from apm-cli==0.39.2 apm "$@"; }
W=$(mktemp -d)
cd "$W" && git init -q -b main && mkdir .okf
cat > apm.yml <<'YML'
name: probe
version: 0.1.0
dependencies:
  apm:
    - git: https://github.com/JasperHG90/kmctl.git
      path: packages/kmctl/apm
      ref: v0.18.0
targets:
  - claude
  - antigravity
YML
apm --version
echo "===== apm install (claude + antigravity) ====="
apm install 2>&1 | grep -v '^\s*$' | tail -30
git add -A >/dev/null; git -c user.email=t@e -c user.name=t commit -qm install

echo "===== 1. agents APM wrote for Antigravity ====="
agy_agents=$(find .agents -path .agents/skills -prune -o -path .agents/rules -prune -o -type f -name '*.md' -print | sort)
echo "${agy_agents:-none}"
echo "okf's agents in apm_modules: $(ls apm_modules/scaccogatto/okf-skills/agents | tr '\n' ' ')"
echo "Claude agents: $(ls .claude/agents 2>/dev/null | tr '\n' ' ')"

echo "===== 2. okf's Stop handler in .agents/hooks.json ====="
okf_stop=$(python3 -c 'import json;d=json.load(open(".agents/hooks.json"));print("\n".join(h["command"] for g in d.values() for h in g.get("Stop",[]) if "okf-stop-check" in h["command"] and "executionNum" not in h["command"]))')
echo "${okf_stop:-none}"
script=$(printf '%s' "$okf_stop" | sed -n 's/.*bash "\([^"]*\)".*/\1/p')
if [ -n "$script" ]; then
  (cd .agents && [ -f "$script" ]) && stop_ok=yes || stop_ok=no
  echo "the script path resolves from .agents/ (agy's hook cwd, spike:apm-hands-back/3): $stop_ok"
else stop_ok=yes; fi

echo "===== 3. okf-skills for Claude Code ====="
echo "okf skills in .claude/skills: $(ls .claude/skills | grep -xE 'okf|validate|backfill|visualize' | tr '\n' ' ')"
echo "Claude hooks: $(python3 -c 'import json;print(list(json.load(open(".claude/settings.json")).get("hooks",{})))')"

echo "===== 4. apm audit --ci, no patch ====="
apm audit --ci 2>&1 | grep -E '^\| \[|failed|passed' ; echo "audit exit ${PIPESTATUS[0]}"

echo "===== 5. kmctl plugin patch from $TREE ====="
uv run --project "$TREE" kmctl plugin patch 2>&1 | tail -4
git status --short
timeout 60 /home/vscode/.local/bin/agy plugin validate --json .agents/plugins/kmctl 2>&1 | python3 -c 'import json,sys;d=json.load(sys.stdin);print("agy validate:",d["components"],[(f["severity"],f["message"]) for f in d["findings"]])'

echo "===== verdict ====="
[ -n "$agy_agents" ] && agents_ok=yes || agents_ok=no
echo "APM writes agy agents: $agents_ok; okf Stop handler runnable in agy: $stop_ok"
[ "$agents_ok" = yes ] && [ "$stop_ok" = yes ]
