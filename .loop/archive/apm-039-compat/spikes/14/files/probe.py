"""Spike apm-039-compat: in user scope, does okf-skills in plain shorthand (no
skills:) install, after `apm approve -g`, as a native Claude Code plugin that
`claude plugin list` shows installed and enabled, from a git repo and from a
git worktree of it?  Scratch HOME and CLAUDE_CONFIG_DIR, both empty.

Exits 0 only when the second install exits 0, okf lands as a native plugin,
`claude plugin list --json` shows it enabled from both the repo and the
worktree, and the real /home/vscode/.claude/settings.json is unchanged.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRATCH = Path(__file__).resolve().parent
REAL_SETTINGS = Path("/home/vscode/.claude/settings.json")
REPO = "/home/vscode/workspace"
HOOK_CMD = 'sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"'


def build_pkg(root: Path) -> Path:
    root.mkdir(parents=True)
    arc = subprocess.run(["git", "-C", REPO, "archive", "origin/main", "packages/kmctl/apm"],
                         capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(root)], input=arc, check=True)
    pkg = root / "packages" / "kmctl" / "apm"
    for harness in ("claude", "antigravity"):
        sub = pkg / harness
        (sub / "kmctl-briefing.sh").write_text(
            "#!/bin/sh\ncommand -v kmctl >/dev/null 2>&1 && kmctl briefing\nexit 0\n")
        hj = sub / ".apm" / "hooks" / "hooks.json"
        data = json.loads(hj.read_text())
        for g in data["hooks"]["SessionStart"]:
            for h in g["hooks"]:
                h["command"] = HOOK_CMD
        hj.write_text(json.dumps(data, indent=2))
    text = (pkg / "apm.yml").read_text()
    assert "    - scaccogatto/okf-skills#a8b96420de90d102c43cda1693d01ec4f925f2ab\n" in text
    return pkg


def run(cmd, env, cwd, label):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=240)
    print(f"\n===== {label}: $ {' '.join(map(str, cmd))} (cwd {cwd}) -> exit {r.returncode}")
    print("\n".join(l for l in r.stdout.splitlines() if any(k in l for k in ("[!]","[x]","[*]","rror","pprov","ark","native","Install")))[-4000:])
    print("STDERR:", r.stderr[-3000:])
    return r


def tree(base: Path):
    for p in sorted(base.rglob("*")):
        rel = p.relative_to(base)
        if any(x in rel.parts for x in ("apm_modules", ".git", ".cache")):
            continue
        if len(rel.parts) <= 6:
            print("  ", str(rel) + ("/" if p.is_dir() else ""))


def main() -> int:
    before = REAL_SETTINGS.read_text().count("kmctl") if REAL_SETTINGS.exists() else -1
    before_b = REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b""
    tmp = Path(tempfile.mkdtemp(prefix="run-", dir=SCRATCH))
    home = tmp / "home"
    cfg = home / ".claude"
    cfg.mkdir(parents=True)
    env = dict(os.environ, HOME=str(home), CLAUDE_CONFIG_DIR=str(cfg))
    env.pop("APM_HOME", None)
    pkg = build_pkg(tmp / "pkg")
    print("okf line in apm.yml:", [l for l in (pkg / "apm.yml").read_text().splitlines() if "okf" in l])

    r1 = run(["apm", "install", "-g", "--target", "claude", str(pkg)], env, tmp, "install 1")
    print("parked/approval lines 1:", [l.strip() for l in r1.stdout.splitlines()
                                        if "ark" in l or "pprov" in l or "xecutable" in l])
    run(["apm", "approve", "-g", "--pending"], env, tmp, "pending")
    ra = run(["apm", "approve", "-g", "scaccogatto/okf-skills"], env, tmp, "approve")
    r2 = run(["apm", "install", "-g", "--target", "claude", str(pkg)], env, tmp, "install 2")
    rk = run(["apm", "approve", "-g", str(pkg)], env, tmp, "approve kmctl pkg")
    rk2 = run(["apm", "approve", "-g", "local:" + str(pkg / "claude")], env, tmp, "approve kmctl claude")
    r3 = run(["apm", "install", "-g", "--target", "claude", str(pkg)], env, tmp, "install 3")
    run(["apm", "approve", "-g", "--list"], env, tmp, "approve list")
    print("parked/approval lines 2:", [l.strip() for l in r2.stdout.splitlines()
                                        if "ark" in l or "pprov" in l or "xecutable" in l])

    s = cfg / "settings.json"
    sd = json.loads(s.read_text()) if s.exists() else {}
    print("settings.json:", json.dumps(sd, indent=1))
    for mf in (home / ".claude.json", cfg / ".claude.json"):
        if mf.exists():
            md = json.loads(mf.read_text())
            print(mf, "mcpServers:", sorted(md.get("mcpServers", {})))
    for p in sorted(home.rglob("*")):
        rel = p.relative_to(home)
        if "apm_modules" in rel.parts or ".cache" in rel.parts:
            continue
        if p.name in ("installed_plugins.json", "known_marketplaces.json") or p.name in ("_never_", "marketplace.json", "hooks.json", ".mcp.json",
                      "installed_plugins.json", "known_marketplaces.json"):
            print(f"\n--- {rel} ---\n{p.read_text()[:2500]}")
    plug = home / ".agents" / "plugins" / "okf"
    print("okf plugin dir skills:", sorted(p.parent.name for p in plug.glob("skills/*/SKILL.md")),
          "stop hook:", (plug / "hooks" / "hooks.json").exists(), "mcp:", (plug / ".mcp.json").exists())
    print("kmctl SessionStart hooks:", [h.get("command") for g in sd.get("hooks", {}).get("SessionStart", []) for h in g.get("hooks", [])])
    print("loose skills in cfg/skills:", sorted(p.parent.name for p in (cfg / "skills").glob("*/SKILL.md")))
    okf_skills = [str(p.relative_to(home)) for p in home.rglob("SKILL.md")
                  if "apm_modules" not in p.parts and "okf" in str(p).lower()]
    print("okf-ish SKILL.md paths:", okf_skills)

    # Claude Code view, from a scratch repo and a worktree of it
    repo = tmp / "repo"
    repo.mkdir()
    g = lambda *a, cwd=repo: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)
    g("init", "-q")
    (repo / "f").write_text("x\n")
    g("add", "f")
    g("-c", "user.name=s", "-c", "user.email=s@s", "commit", "-qm", "init")
    wt = tmp / "wt"
    g("worktree", "add", "-q", str(wt))
    enabled = {}
    for where in (repo, wt):
        r = run(["claude", "plugin", "list", "--json"], env, where, f"plugin list {where.name}")
        run(["claude", "plugin", "marketplace", "list", "--json"], env, where, f"marketplace list {where.name}")
        try:
            data = json.loads(r.stdout)
        except Exception:
            data = []
        items = data if isinstance(data, list) else data.get("plugins", data.get("installed", []))
        okf = [i for i in items if "okf" in json.dumps(i).lower()]
        enabled[where.name] = bool(okf) and all(i.get("enabled", True) for i in okf) and \
            all(not i.get("errors") for i in okf)
        print(where.name, "okf entries:", okf)
        if okf and okf[0].get("id"):
            run(["claude", "plugin", "details", okf[0]["id"]], env, where, f"details {where.name}")

    run(["claude", "plugin", "validate", str(home / ".agents" / "plugins")], env, repo, "validate marketplace")
    run(["claude", "plugin", "validate", str(home / ".agents" / "plugins" / "okf")], env, repo, "validate okf plugin")
    after = REAL_SETTINGS.read_text().count("kmctl") if REAL_SETTINGS.exists() else -1
    real_ok = before_b == (REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b"")
    print(f"\nreal settings kmctl count before {before} after {after}; bytes unchanged: {real_ok}")
    print("exits: install1", r1.returncode, "install3", r3.returncode, "approve kmctl", rk.returncode, rk2.returncode, "approve", ra.returncode, "install2", r2.returncode)
    print("okf enabled per claude:", enabled)
    ok = r2.returncode == 0 and all(enabled.values()) and real_ok
    print("RESULT:", "risk does not hold" if ok else "risk holds")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
