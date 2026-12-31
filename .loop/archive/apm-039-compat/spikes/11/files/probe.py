"""Spike R2, user scope (apm-039-compat): with no prior APM history at all, does
`apm install -g --target claude <patched kmctl pkg>` with APM 0.39.3 deploy
okf-skills as loose skills (okf entry has `skills: ["*"]`), or does it go
native plugin / fail?  Scratch HOME and CLAUDE_CONFIG_DIR, both empty.

If the default install fails or goes native, the same fresh install is retried
with --legacy-skill-paths (the only skill-layout option in `apm install --help`)
for comparison. Exits 0 only when the default fresh install exits 0, deploys
okf's skills loose, writes no okf native plugin, and the real
/home/vscode/.claude/settings.json is unchanged.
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
OKF_NEW = ('{git: https://github.com/scaccogatto/okf-skills.git, '
           'ref: a8b96420de90d102c43cda1693d01ec4f925f2ab, skills: ["*"]}')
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
    yml = pkg / "apm.yml"
    text = yml.read_text()
    old = "    - scaccogatto/okf-skills#a8b96420de90d102c43cda1693d01ec4f925f2ab\n"
    assert old in text, "okf-skills line not found"
    yml.write_text(text.replace(old, f"    - {OKF_NEW}\n"))
    return pkg


def tree(base: Path, skip=("apm_modules", ".git", ".cache")) -> list[str]:
    out = []
    for p in sorted(base.rglob("*")):
        rel = p.relative_to(base)
        if any(part in skip for part in rel.parts):
            continue
        if len(rel.parts) <= 4:
            out.append(str(rel) + ("/" if p.is_dir() else ""))
    return out


def inspect(home: Path) -> dict:
    cfg = home / ".claude"
    res = {}
    print("--- tree of scratch HOME (depth<=4, no apm_modules) ---")
    for line in tree(home):
        print("  ", line)
    s = cfg / "settings.json"
    sd = json.loads(s.read_text()) if s.exists() else {}
    res["enabledPlugins"] = sd.get("enabledPlugins")
    hooks = []
    for g in sd.get("hooks", {}).get("SessionStart", []):
        for h in g.get("hooks", []):
            hooks.append(h.get("command", ""))
    res["SessionStart"] = hooks
    print("settings.json:", json.dumps(sd, indent=1)[:2500])
    for mf in (home / ".claude.json", cfg / ".claude.json", cfg / "mcp.json", home / ".mcp.json"):
        if mf.exists():
            md = json.loads(mf.read_text())
            res.setdefault("mcp", {})[str(mf.relative_to(home))] = sorted(md.get("mcpServers", {}))
    okf_names = {"okf", "validate", "backfill", "visualize"}
    okf_loose = [str(p.relative_to(home)) for base in (cfg / "skills", home / ".agents" / "skills")
                 if base.is_dir() for p in base.glob("*/SKILL.md") if p.parent.name in okf_names]
    res["okf_loose_skills"] = okf_loose
    plug = [str(p.relative_to(home)) for p in home.rglob("*")
            if "plugins" in p.relative_to(home).parts and "okf" in p.name.lower()]
    res["okf_plugin_paths"] = plug[:20]
    return res


def attempt(tmp: Path, pkg: Path, name: str, extra: list[str]) -> tuple[int, dict]:
    home = tmp / f"home-{name}"
    (home / ".claude").mkdir(parents=True)
    env = dict(os.environ, HOME=str(home), CLAUDE_CONFIG_DIR=str(home / ".claude"))
    env.pop("APM_HOME", None)
    cmd = ["apm", "install", "-g", "--target", "claude", *extra, str(pkg)]
    r = subprocess.run(cmd, cwd=tmp, env=env, capture_output=True, text=True)
    print(f"\n===== {name}: $ {' '.join(cmd)} -> exit {r.returncode}")
    print(r.stdout[-5000:])
    print("STDERR:", r.stderr[-2500:])
    res = inspect(home)
    res["parked"] = [l.strip() for l in r.stdout.splitlines() if "Parked native plugin" in l]
    print(f"{name} summary:", json.dumps(res, indent=1))
    return r.returncode, res


def main() -> int:
    before = REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b""
    tmp = Path(tempfile.mkdtemp(prefix="run-", dir=SCRATCH))
    print("workdir", tmp)
    pkg = build_pkg(tmp / "pkg")
    print(Path(pkg / "apm.yml").read_text())
    code, res = attempt(tmp, pkg, "default", [])
    plugin_okf = bool(res["okf_plugin_paths"]) or any(
        "okf" in k.lower() for k in (res["enabledPlugins"] or {}))
    ok = code == 0 and bool(res["okf_loose_skills"]) and not plugin_okf
    if not ok:
        attempt(tmp, pkg, "legacy-skill-paths", ["--legacy-skill-paths"])
    after = REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b""
    real_ok = before == after
    print("\nreal /home/vscode/.claude/settings.json unchanged:", real_ok)
    print("default: exit", code, "okf loose:", bool(res["okf_loose_skills"]), "okf native:", plugin_okf)
    ok = ok and real_ok
    print("RESULT:", "risk does not hold" if ok else "risk holds")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
