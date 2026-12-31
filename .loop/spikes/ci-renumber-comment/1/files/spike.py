"""R1: on GitHub's merge checkout, does decision_renumbers name the record whose path diff_ranges keys?

Builds a throwaway repo: 0001 on main; PR branch adds 0002-pr; main then adds
0002-main. Checks out the merge commit as actions/checkout does for
pull_request (base merged with --no-ff of the PR head), then in that checkout
calls kmctl's decision_renumbers(root, "origin/main") and agent.py's
diff_ranges(repo, merge-base(head, base), head) with head = the PR head SHA.
Exits 0 only when the renumbered record's path is a diff_ranges key.
"""

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

AGENT = Path("/home/vscode/workspace/action/agent.py")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


def record(repo: Path, name: str, title: str) -> None:
    path = repo / ".okf" / "decisions" / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\ntype: decision\ntitle: {title}\n---\n\n# {title}\n\nBody.\n")


def main() -> int:
    from kmctl.checks import decision_renumbers

    spec = importlib.util.spec_from_file_location("agent", AGENT)
    agent = importlib.util.module_from_spec(spec)
    sys.modules["agent"] = agent
    spec.loader.exec_module(agent)

    top = Path(tempfile.mkdtemp())
    origin, work = top / "origin.git", top / "author"
    ident = ["-c", "user.name=s", "-c", "user.email=s@x"]
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True)
    record(work, "0001-first", "ADR 0001 First")
    git(work, "add", "-A"); git(work, *ident, "commit", "-qm", "first")
    git(work, "push", "-q", "origin", "HEAD:main")
    git(work, "checkout", "-qb", "pr")
    record(work, "0002-pr", "ADR 0002 PR")
    git(work, "add", "-A"); git(work, *ident, "commit", "-qm", "pr adds 0002")
    git(work, "push", "-q", "origin", "pr")
    head = git(work, "rev-parse", "HEAD")
    git(work, "checkout", "-q", "main")
    record(work, "0002-main", "ADR 0002 Main")
    git(work, "add", "-A"); git(work, *ident, "commit", "-qm", "main adds 0002")
    git(work, "push", "-q", "origin", "main")

    # The CI checkout: fetch-depth 0, then the merge commit of head into base.
    ci = top / "ci"
    subprocess.run(["git", "clone", "-q", str(origin), str(ci)], check=True)
    git(ci, "checkout", "-q", "--detach", "origin/main")
    git(ci, *ident, "merge", "-q", "--no-ff", "-m", "Merge pr into main", head)
    print("checkout HEAD parents:", git(ci, "rev-list", "--parents", "-n1", "HEAD"))
    print("files:", sorted(p.name for p in (ci / ".okf/decisions").glob("*.md")))

    moves = decision_renumbers(ci, "origin/main")
    print("decision_renumbers:", moves)
    fork = git(ci, "merge-base", head, "origin/main")
    ranges = agent.diff_ranges(ci, fork, head)
    print("diff_ranges keys:", sorted(ranges))
    print("diff_ranges:", ranges)

    if len(moves) != 1:
        print("FAIL: expected exactly one move")
        return 1
    old, new = moves[0]
    path = f".okf/{old}.md"
    print(f"move {old} -> {new}; path {path}")
    if old != "decisions/0002-pr" or not new.startswith("decisions/0003-"):
        print("FAIL: not the PR's record moved to 0003")
        return 1
    if path not in ranges:
        print("FAIL: path is not a diff_ranges key")
        return 1
    if ".okf/decisions/0002-main.md" in ranges:
        print("FAIL: diff_ranges also keys the base's record")
        return 1
    print("OK: the record decision_renumbers names is the path diff_ranges keys")
    return 0


if __name__ == "__main__":
    sys.exit(main())
