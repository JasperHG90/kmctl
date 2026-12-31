"""Spike R1 (apm-039-compat): does APM 0.39.3 deploy a SessionStart hook that runs
a script shipped at the sub-package ROOT (sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"),
for Claude Code (project and -g) and Antigravity (project), and does each deployed
script exit 0 with kmctl missing from PATH?  Exits 0 only when every check passes.

Every probe lives in a fresh temp dir; -g runs with HOME and CLAUDE_CONFIG_DIR in
that dir, and the real ~/.claude/settings.json is checked to be untouched.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_SETTINGS = Path("/home/vscode/.claude/settings.json")
HOOK_CMD = 'sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"'

CLAUDE_SH = """#!/bin/sh
# kmctl's SessionStart briefing for Claude Code. Never blocks a session.
if ! command -v kmctl >/dev/null 2>&1; then
  echo '[kmctl] kmctl is not installed, so there is no knowledge briefing.'
  exit 0
fi
kmctl briefing || echo '[kmctl] kmctl briefing failed; run kmctl briefing in a terminal.'
exit 0
"""
AGY_SH = """#!/bin/sh
# kmctl's SessionStart briefing for Antigravity: stdout is always JSON.
if ! command -v kmctl >/dev/null 2>&1; then
  echo '{}'
  exit 0
fi
if out=$(kmctl briefing --format antigravity 2>/dev/null); then
  printf '%s\\n' "$out"
else
  echo '{}'
fi
exit 0
"""

failures: list[str] = []


def check(ok: bool, label: str) -> None:
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        failures.append(label)


def run(cmd, cwd, env=None):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    print(f"$ {' '.join(map(str, cmd))}  (cwd={cwd}) -> {r.returncode}")
    print(r.stdout[-1500:], r.stderr[-1500:])
    return r


def make_pkg(root: Path, harness: str) -> Path:
    pkg = root / "pkgs" / harness
    (pkg / ".apm" / "hooks").mkdir(parents=True)
    (pkg / "apm.yml").write_text(
        f"name: kmctl-{harness}\nversion: 1.0.0\ndescription: probe\n"
        f"targets:\n  - {harness}\n"
    )
    (pkg / "kmctl-briefing.sh").write_text(CLAUDE_SH if harness == "claude" else AGY_SH)
    hooks = {
        "hooks": {
            "SessionStart": [
                {
                    "matcher": "*",
                    "hooks": [{"type": "command", "command": HOOK_CMD, "timeout": 10}],
                }
            ]
        }
    }
    (pkg / ".apm" / "hooks" / "hooks.json").write_text(json.dumps(hooks, indent=2))
    return pkg


def script_path_from(command: str, env_map: dict[str, str], base: Path) -> Path:
    m = re.fullmatch(r'sh "([^"]+)"', command)
    if not m:
        return Path("/nonexistent-unparsed")
    p = m.group(1)
    for k, v in env_map.items():
        p = p.replace("${" + k + "}", v).replace("$" + k, v)
    return (base / p).resolve() if not os.path.isabs(p) else Path(p)


def run_script(path: Path, cwd: Path, home: str) -> subprocess.CompletedProcess:
    env = {"PATH": "/usr/bin:/bin", "HOME": home}
    probe = subprocess.run(["sh", "-c", "command -v kmctl"], env=env, capture_output=True)
    check(probe.returncode != 0, "kmctl is absent from PATH=/usr/bin:/bin")
    r = subprocess.run(["sh", str(path)], cwd=cwd, env=env, capture_output=True, text=True)
    print(f"script {path} -> exit {r.returncode}, stdout={r.stdout!r}")
    return r


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="apm-r1-", dir=Path(__file__).resolve().parent))
    print("workdir", tmp)
    before_real = REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b""
    claude_pkg = make_pkg(tmp, "claude")
    agy_pkg = make_pkg(tmp, "antigravity")
    base_env = dict(os.environ)

    # 1. project scope, Claude Code
    proj = tmp / "proj-claude"
    proj.mkdir()
    run(["git", "init", "-q"], proj)
    (proj / "apm.yml").write_text(
        f"name: probe\nversion: 0.0.1\ndependencies:\n  apm:\n    - {claude_pkg}\n"
    )
    r = run(["apm", "install", "--target", "claude"], proj, base_env)
    check(r.returncode == 0 and "Cannot verify" not in r.stdout + r.stderr,
          "claude project: apm install accepts the hook")
    settings = proj / ".claude" / "settings.json"
    cmds = []
    if settings.exists():
        data = json.loads(settings.read_text())
        cmds = [h["command"] for g in data.get("hooks", {}).get("SessionStart", [])
                for h in g.get("hooks", []) if "kmctl-briefing" in h.get("command", "")]
    check(len(cmds) == 1, f"claude project: one SessionStart hook in .claude/settings.json {cmds}")
    if cmds:
        sp = script_path_from(cmds[0], {"CLAUDE_PROJECT_DIR": str(proj)}, proj)
        check(sp.is_file(), f"claude project: script exists at {sp}")
        if sp.is_file():
            out = run_script(sp, proj, str(tmp / "nohome"))
            check(out.returncode == 0, "claude project: script exits 0 without kmctl")
            print("claude project: files beside the script:",
                  sorted(p.name for p in sp.parent.iterdir()))

    # 2. project scope, Antigravity (agy runs hooks with cwd .agents/)
    proj = tmp / "proj-agy"
    proj.mkdir()
    run(["git", "init", "-q"], proj)
    (proj / "apm.yml").write_text(
        f"name: probe\nversion: 0.0.1\ndependencies:\n  apm:\n    - {agy_pkg}\n"
    )
    r = run(["apm", "install", "--target", "antigravity"], proj, base_env)
    check(r.returncode == 0 and "Cannot verify" not in r.stdout + r.stderr,
          "antigravity project: apm install accepts the hook")
    hj = proj / ".agents" / "hooks.json"
    cmds = []
    if hj.exists():
        data = json.loads(hj.read_text())
        print("agents/hooks.json:", json.dumps(data))
        for groups in data.values():
            for h in groups.get("SessionStart", []):
                hs = h.get("hooks", [h])
                cmds += [x["command"] for x in hs if "kmctl-briefing" in x.get("command", "")]
    check(len(cmds) == 1, f"antigravity project: one SessionStart hook in .agents/hooks.json {cmds}")
    if cmds:
        agents = proj / ".agents"
        sp = script_path_from(cmds[0], {}, agents)
        check(sp.is_file(), f"antigravity project: script resolves from .agents/ to {sp}")
        if sp.is_file():
            out = run_script(sp, agents, str(tmp / "nohome"))
            check(out.returncode == 0, "antigravity project: script exits 0 without kmctl")
            try:
                ok = json.loads(out.stdout) == {}
            except ValueError:
                ok = False
            check(ok, "antigravity project: stdout is the JSON {}")

    # 3. user scope, Claude Code, in a scratch HOME and CLAUDE_CONFIG_DIR
    home = tmp / "home"
    (home / ".claude").mkdir(parents=True)
    env = dict(base_env, HOME=str(home), CLAUDE_CONFIG_DIR=str(home / ".claude"))
    r = run(["apm", "install", "-g", "--target", "claude", str(claude_pkg)], tmp, env)
    check(r.returncode == 0 and "Cannot verify" not in r.stdout + r.stderr,
          "claude -g: apm install accepts the hook")
    settings = home / ".claude" / "settings.json"
    cmds = []
    if settings.exists():
        data = json.loads(settings.read_text())
        cmds = [h["command"] for g in data.get("hooks", {}).get("SessionStart", [])
                for h in g.get("hooks", []) if "kmctl-briefing" in h.get("command", "")]
    check(len(cmds) == 1, f"claude -g: one SessionStart hook in scratch ~/.claude/settings.json {cmds}")
    if cmds:
        sp = script_path_from(cmds[0], {"HOME": str(home)}, home)
        check(sp.is_file(), f"claude -g: script exists at {sp}")
        if sp.is_file():
            out = run_script(sp, tmp, str(home))
            check(out.returncode == 0, "claude -g: script exits 0 without kmctl")

    after_real = REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b""
    check(before_real == after_real and b"kmctl-briefing" not in after_real,
          "real /home/vscode/.claude/settings.json untouched")

    print(f"\n{len(failures)} failure(s)")
    for f in failures:
        print(" -", f)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
