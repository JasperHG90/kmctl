"""Does APM 0.39.3 install a subfolder package from the githttp.py fixture server?

Run from a checkout of the repository (the spike worktree): it starts
packages/kmctl/tests/fixtures/githttp.py as the tests do, serves a tiny
package repo with the package in a subfolder at a tag, and runs
`apm install --allow-insecure` with apm-cli==0.39.3 in a probe consumer.
Exits 0 only when the install succeeds and the skill is deployed.
"""

import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

FIXTURE = Path.cwd() / "packages/kmctl/tests/fixtures/githttp.py"
work = Path(tempfile.mkdtemp())


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


# Package repo: package in subfolder "apm", one skill.
src = work / "src"
skill = src / "apm/.apm/skills/probe-skill"
skill.mkdir(parents=True)
(src / "apm/apm.yml").write_text(yaml.safe_dump({"name": "probe", "version": "0.1.0"}))
(skill / "SKILL.md").write_text(
    "---\nname: probe-skill\ndescription: Probe skill for the spike.\n---\n\nHello.\n"
)
git("init", "-q", "-b", "main", cwd=src)
git("add", "-A", cwd=src)
git("-c", "user.email=t@e.invalid", "-c", "user.name=t", "commit", "-qm", "tree", cwd=src)
git("tag", "v0.1.0", cwd=src)
root = work / "served"
(root / "o").mkdir(parents=True)
git("clone", "-q", "--bare", str(src), str(root / "o" / "probe.git"), cwd=work)

with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
server = subprocess.Popen([sys.executable, "-I", str(FIXTURE), str(root), str(port)])
try:
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    consumer = work / "consumer"
    consumer.mkdir()
    git("init", "-q", cwd=consumer)
    entry = {
        "git": f"http://127.0.0.1:{port}/o/probe.git",
        "path": "apm",
        "ref": "v0.1.0",
        "allow_insecure": True,
    }
    manifest = {
        "name": "consumer",
        "version": "0.1.0",
        "dependencies": {"apm": [entry]},
        "targets": ["claude"],
    }
    (consumer / "apm.yml").write_text(yaml.safe_dump(manifest))
    (consumer / ".claude").mkdir()
    proc = subprocess.run(
        ["uvx", "--from", "apm-cli==0.39.3", "apm", "install", "--allow-insecure"],
        cwd=consumer,
        capture_output=True,
        text=True,
    )
    print("apm exit:", proc.returncode)
    print(proc.stdout)
    print(proc.stderr, file=sys.stderr)
    deployed = consumer / ".claude/skills/probe-skill/SKILL.md"
    print("deployed skill exists:", deployed.is_file())
    print("files under consumer:")
    for p in sorted(consumer.rglob("*")):
        if ".git/" not in str(p) and p.is_file():
            print(" ", p.relative_to(consumer))
    sys.exit(0 if proc.returncode == 0 and deployed.is_file() else 1)
finally:
    server.terminate()
