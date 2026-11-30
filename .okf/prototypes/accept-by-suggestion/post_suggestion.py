"""Post a review comment that suggests accepting each draft decision a pull request adds or edits.

Stands in for the CI comment: for every decision file in the PR whose front
matter says ``status: draft``, it suggests replacing that line with
``status: stable`` plus a ``verified`` entry naming the PR author. The
person accepts by clicking "Commit suggestion".

Usage: uv run python post_suggestion.py OWNER/REPO PR_NUMBER
"""

import json
import subprocess
import sys
from datetime import UTC, datetime

from pydantic import BaseModel


class PullRequest(BaseModel):
    """The fields of a pull request this script reads from ``gh pr view``."""

    headRefOid: str
    author: dict[str, object]
    files: list[dict[str, object]]


def gh(*args: str, stdin: str | None = None) -> str:
    """Run ``gh`` with ``args`` and return its stdout, raising on failure."""
    done = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, check=True)
    return done.stdout


def draft_line(repo: str, path: str, sha: str) -> int | None:
    """Return the 1-based line of ``status: draft`` in the file's front matter at ``sha``, or None."""
    text = gh("api", f"repos/{repo}/contents/{path}?ref={sha}", "-H", "Accept: application/vnd.github.raw")
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return None
    for number, line in enumerate(lines[1:], start=2):
        if line == "---":
            return None
        if line.strip() == "status: draft":
            return number
    return None


def main(repo: str, number: str) -> None:
    """Post one suggestion per draft decision in pull request ``number`` of ``repo``."""
    pr = PullRequest.model_validate_json(gh("pr", "view", number, "--repo", repo, "--json", "headRefOid,author,files"))
    login = str(pr.author["login"])
    at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    for f in pr.files:
        path = str(f["path"])
        if not (path.startswith(".okf/decisions/") and path.endswith(".md")) or path.endswith("index.md"):
            continue
        line = draft_line(repo, path, pr.headRefOid)
        if line is None:
            continue
        url = f"https://github.com/{repo}/blob/{pr.headRefOid}/{path}"
        body = (
            f"[`{path.removeprefix('.okf/decisions/')}`]({url}) is a draft. Read it, and if you "
            "stand behind it, click **Commit suggestion** to accept it under your name.\n\n"
            f"```suggestion\nstatus: stable\nverified:\n  - by: human:{login}\n    at: {at}\n```"
        )
        payload = {"body": body, "commit_id": pr.headRefOid, "path": path, "line": line, "side": "RIGHT"}
        posted = json.loads(gh("api", f"repos/{repo}/pulls/{number}/comments", "--input", "-", stdin=json.dumps(payload)))
        print(f"{path}:{line} -> {posted['html_url']}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
