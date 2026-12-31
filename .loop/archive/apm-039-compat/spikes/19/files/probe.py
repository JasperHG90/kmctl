"""Spike R6d (apm-039-compat): one switch for both scopes, uninstall with 0.33.0.

A project scope [claude, antigravity]: kmctl v1.0.0 installed with APM 0.33.0,
  `apm uninstall <kmctl>` with 0.33.0, then apm.yml pointed at the patched
  package and `apm install` with 0.39.3.
B user scope (-g, claude): kmctl v1.0.0 installed with 0.33.0, `apm uninstall -g`
  with 0.33.0, then `apm install -g --target claude <pkg>` with 0.39.3.
Prints what each 0.33.0 uninstall left behind.
The patched package declares okf as its four skill folders and runs the
briefing from a script at each sub-package root. Exits 0 only when both paths
come out clean and the real ~/.claude/settings.json is unchanged.
Usage: python3 probe.py SCRATCH_DIR
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRATCH = Path(sys.argv[1]).resolve()
REAL_SETTINGS = Path("/home/vscode/.claude/settings.json")
REPO = "/home/vscode/workspace"
OLD_DEP = "{git: https://github.com/JasperHG90/kmctl.git, path: packages/kmctl/apm, ref: v1.0.0}"
OKF_SHA = "a8b96420de90d102c43cda1693d01ec4f925f2ab"
OKF_SKILLS = ("okf", "validate", "backfill", "visualize")
OKF_NEW = "".join(f"    - scaccogatto/okf-skills/skills/{s}#{OKF_SHA}\n" for s in OKF_SKILLS)
HOOK_CMD = 'sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"'
APM33 = ["uvx", "--from", "apm-cli==0.33.0", "apm"]
APM39 = ["apm"]
UNINSTALL_IDS = ["github.com/JasperHG90/kmctl/packages/kmctl/apm",
                 "JasperHG90/kmctl/packages/kmctl/apm"]


def run(cmd, cwd, env=None, must=True):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    print(f"$ {' '.join(map(str, cmd))}  (cwd={cwd}) -> {r.returncode}")
    print(r.stdout[-3000:], r.stderr[-1500:])
    if must and r.returncode != 0:
        raise SystemExit(f"command failed: {cmd}")
    return r


def commands(path: Path, event: str) -> list[str]:
    """Every hook command under `event`, whatever the nesting."""
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    # Claude nests events under "hooks", Antigravity under "apm".
    hooks = data.get("hooks") or data.get("apm") or data
    out = []

    def walk(x):
        if isinstance(x, dict):
            for k in ("command", "bash", "powershell"):
                if isinstance(x.get(k), str):
                    out.append(x[k])
            for v in x.values():
                if isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(hooks.get(event, []))
    return out


def kmctl(cmds):
    return [c for c in cmds if "kmctl briefing" in c or "kmctl-briefing.sh" in c]


def okf(cmds):
    return [c for c in cmds if "okf" in c]


def report(label, root: Path, agents=True):
    cs = root / ".claude" / "settings.json"
    ah = root / ".agents" / "hooks.json"
    r = {"claude kmctl": kmctl(commands(cs, "SessionStart")),
         "claude okf Stop": okf(commands(cs, "Stop"))}
    if agents:
        r["agents kmctl"] = kmctl(commands(ah, "SessionStart"))
        r["agents okf Stop"] = okf(commands(ah, "Stop"))
    print(f"--- {label} ---")
    for k, v in r.items():
        print(f"  {k}: {len(v)}")
        for c in v:
            print("     ", c[:120])
    return r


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
                for k in ("command", "bash"):
                    if k in h:
                        h[k] = HOOK_CMD
        hj.write_text(json.dumps(data, indent=2))
    yml = pkg / "apm.yml"
    text = yml.read_text()
    old = "    - scaccogatto/okf-skills#a8b96420de90d102c43cda1693d01ec4f925f2ab\n"
    assert old in text, "okf-skills line not found"
    yml.write_text(text.replace(old, OKF_NEW))
    print("patched apm.yml deps:\n", yml.read_text()[:900])
    return pkg


def project_yml(dep: str) -> str:
    return (f"name: probe\nversion: 0.0.1\ntargets:\n  - claude\n  - antigravity\n"
            f"dependencies:\n  apm:\n    - {dep}\n")


def uninstall(apm, cwd, env=None, glob=False):
    for ident in UNINSTALL_IDS:
        cmd = apm + ["uninstall"] + (["-g"] if glob else []) + [ident]
        r = run(cmd, cwd, env, must=False)
        if r.returncode == 0:
            return ident
    return None


def good_script(lst):
    return len(lst) == 1 and "kmctl-briefing.sh" in lst[0] and "kmctl briefing" not in lst[0]


def no_root_okf_stop(lst):
    return not any(".agents/hooks/" in c for c in lst)


def skills_ok(d: Path):
    names = sorted(x.name for x in d.iterdir()) if d.exists() else []
    print(f"  skills in {d}: {names}")
    return all(s in names for s in OKF_SKILLS)


def leftovers(label: str, root: Path, dirs: tuple[str, ...]) -> None:
    """Print every file under ``dirs`` of ``root`` and each settings file's content."""
    print(f"--- leftovers after 0.33.0 uninstall: {label} ---")
    for d in dirs:
        base = root / d
        files = sorted(str(f.relative_to(root)) for f in base.rglob("*") if f.is_file()) if base.exists() else []
        print(f"  {d}: {len(files)} file(s)")
        for f in files:
            print("     ", f)
    for f in (root / ".claude" / "settings.json", root / ".agents" / "hooks.json", root / "apm.yml", root / "apm.lock.yaml"):
        if f.exists():
            print(f"  == {f.relative_to(root)} ==")
            print(f.read_text()[:2500])


def main() -> int:
    before_real = REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b""
    before_count = sum("kmctl" in l for l in before_real.decode(errors="replace").splitlines())
    SCRATCH.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="run-", dir=SCRATCH))
    print("workdir", tmp)
    pkg = build_pkg(tmp / "pkg")
    verdict = {}

    # A: project scope, keep the lockfile.
    a = tmp / "A"
    a.mkdir()
    run(["git", "init", "-q"], a)
    (a / "apm.yml").write_text(project_yml(OLD_DEP))
    run(APM33 + ["install", "--target", "claude,antigravity"], a)
    report("A after 0.33.0", a)
    a_ident = uninstall(APM33, a)
    print("A uninstall id =", a_ident)
    report("A after 0.33.0 uninstall", a)
    leftovers("A", a, (".claude", ".agents", "apm_modules"))
    (a / "apm.yml").write_text(project_yml(str(pkg)))
    r = run(APM39 + ["install", "--target", "claude,antigravity"], a, must=False)
    res = report(f"A after 0.39.3 install (exit {r.returncode})", a)
    checks = {
        "uninstall exit 0": a_ident is not None,
        "install exit 0": r.returncode == 0,
        "claude 1 script kmctl hook": good_script(res["claude kmctl"]),
        "agents 1 script kmctl hook": good_script(res["agents kmctl"]),
        "no root-relative okf Stop": no_root_okf_stop(res["agents okf Stop"] + res["claude okf Stop"]),
        "okf skills in .claude/skills": skills_ok(a / ".claude" / "skills"),
        "okf skills in .agents/skills": skills_ok(a / ".agents" / "skills"),
        "no .agents/plugins": not (a / ".agents" / "plugins").exists(),
        "no enabledPlugins": not (json.loads((a / ".claude" / "settings.json").read_text()).get("enabledPlugins") if (a / ".claude" / "settings.json").exists() else None),
    }
    for k, v in checks.items():
        print(f"  A {k}: {v}")
    verdict["A project, 0.33.0 uninstall then 0.39.3 install"] = all(checks.values())

    # B: user scope.
    home = tmp / "home"
    (home / ".claude").mkdir(parents=True)
    env = dict(os.environ, HOME=str(home), CLAUDE_CONFIG_DIR=str(home / ".claude"))
    run(APM33 + ["install", "-g", "--target", "claude",
                 "JasperHG90/kmctl/packages/kmctl/apm#v1.0.0"], tmp, env)
    report("B -g after 0.33.0", home, agents=False)
    ident = uninstall(APM33, tmp, env, glob=True)
    print("B uninstall id =", ident)
    report("B -g after 0.33.0 uninstall", home, agents=False)
    leftovers("B", home, (".claude", ".apm", ".agents"))
    r = run(APM39 + ["install", "-g", "--target", "claude", str(pkg)], tmp, env, must=False)
    res = report(f"B -g after 0.39.3 install (exit {r.returncode})", home, agents=False)
    cs = home / ".claude" / "settings.json"
    sdata = json.loads(cs.read_text()) if cs.exists() else {}
    checks = {
        "uninstall exit 0": ident is not None,
        "install exit 0": r.returncode == 0,
        "claude 1 script kmctl hook": good_script(res["claude kmctl"]),
        "okf skills in config skills/": skills_ok(home / ".claude" / "skills"),
        "no enabledPlugins": not sdata.get("enabledPlugins"),
    }
    for k, v in checks.items():
        print(f"  B {k}: {v}")
    verdict["B -g, 0.33.0 uninstall then 0.39.3 install"] = all(checks.values())

    after_real = REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b""
    after_count = sum("kmctl" in l for l in after_real.decode(errors="replace").splitlines())
    real_ok = before_real == after_real
    print("\n=== verdict ===")
    for k, v in verdict.items():
        print(f"{k}: {'clean' if v else 'NOT clean'}")
    print(f"real settings.json kmctl lines before={before_count} after={after_count}, bytes unchanged: {real_ok}")
    ok = real_ok and all(verdict.values())
    print("RESULT:", "risk does not hold" if ok else "risk holds")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
