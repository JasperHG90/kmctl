"""Spike R5 (apm-039-compat): with CLAUDE_CONFIG_DIR != $HOME/.claude, does
`apm install -g --target claude` (0.39.3) write a SessionStart hook command whose
script path exists when expanded with the same HOME and CLAUDE_CONFIG_DIR?
Exits 0 only when the deployed command reaches the script and exits 0.
HOME and CLAUDE_CONFIG_DIR both live in a fresh temp dir under this script's folder.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_SETTINGS = Path("/home/vscode/.claude/settings.json")
HOOK_CMD = 'sh "${CLAUDE_PLUGIN_ROOT}/kmctl-briefing.sh"'
SCRIPT = "#!/bin/sh\necho KMCTL_BRIEFING_REACHED\nexit 0\n"


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="apm-r5-", dir=Path(__file__).resolve().parent))
    print("workdir", tmp)
    before = REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b""
    pkg = tmp / "pkgs" / "claude"
    (pkg / ".apm" / "hooks").mkdir(parents=True)
    (pkg / "apm.yml").write_text(
        "name: kmctl-claude\nversion: 1.0.0\ndescription: probe\ntargets:\n  - claude\n")
    (pkg / "kmctl-briefing.sh").write_text(SCRIPT)
    (pkg / ".apm" / "hooks" / "hooks.json").write_text(json.dumps({"hooks": {"SessionStart": [
        {"matcher": "*", "hooks": [{"type": "command", "command": HOOK_CMD, "timeout": 10}]}]}}))

    home = tmp / "home"
    cfg = tmp / "cfg"
    home.mkdir()
    cfg.mkdir()
    env = dict(os.environ, HOME=str(home), CLAUDE_CONFIG_DIR=str(cfg))
    r = subprocess.run(["apm", "install", "-g", "--target", "claude", str(pkg)],
                       cwd=tmp, env=env, capture_output=True, text=True)
    print("apm exit", r.returncode)
    print(r.stdout[-2500:], r.stderr[-2500:])

    print("\nfiles written under scratch HOME and CLAUDE_CONFIG_DIR:")
    for base in (home, cfg):
        for p in sorted(base.rglob("*")):
            if p.is_file() and "/.apm/cache" not in str(p):
                print("  ", p.relative_to(tmp))

    cmds = []
    for s in (cfg / "settings.json", home / ".claude" / "settings.json"):
        if s.exists():
            data = json.loads(s.read_text())
            found = [h["command"] for g in data.get("hooks", {}).get("SessionStart", [])
                     for h in g.get("hooks", []) if "kmctl-briefing" in h.get("command", "")]
            print(f"settings {s.relative_to(tmp)}: kmctl-briefing commands {found}")
            cmds += found
    scripts = [p for p in tmp.rglob("kmctl-briefing.sh") if pkg not in p.parents]
    print("script copies:", [str(p.relative_to(tmp)) for p in scripts])

    ok = False
    for c in cmds:
        # Run the deployed command the way Claude Code would: a shell with the same env.
        run_env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "CLAUDE_CONFIG_DIR": str(cfg)}
        out = subprocess.run(["sh", "-c", c], cwd=tmp, env=run_env, capture_output=True, text=True)
        print(f"\nrun {c!r} -> exit {out.returncode}, stdout={out.stdout!r}, stderr={out.stderr!r}")
        ok = ok or (out.returncode == 0 and "KMCTL_BRIEFING_REACHED" in out.stdout)
        if "${CLAUDE_CONFIG_DIR}" not in c and "$HOME/.claude" in c:
            alt = c.replace("$HOME/.claude", "${CLAUDE_CONFIG_DIR}")
            out = subprocess.run(["sh", "-c", alt], cwd=tmp, env=run_env, capture_output=True, text=True)
            print(f"alt {alt!r} -> exit {out.returncode}, stdout={out.stdout!r}, stderr={out.stderr!r}")

    after = REAL_SETTINGS.read_bytes() if REAL_SETTINGS.exists() else b""
    untouched = before == after and b"kmctl-briefing" not in after
    print("\nreal ~/.claude/settings.json untouched:", untouched)
    print("deployed hook reaches the script:", ok)
    return 0 if (ok and untouched and len(cmds) == 1) else 1


if __name__ == "__main__":
    sys.exit(main())
