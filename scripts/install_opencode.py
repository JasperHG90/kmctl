"""Stage kmctl's payload for opencode and link the plugin shim (the opencode route).

opencode stays out of APM: v1.0.0 removed it as an install target, and this
installer is the route beside it (ADR 0090). Run it from a kmctl checkout:

    python scripts/install_opencode.py            # install into ~/.local/share and ~/.config
    python scripts/install_opencode.py --uninstall
    python scripts/install_opencode.py --dest DIR # payload and link into DIR instead

What install does, once:

- Stages the payload into ``$XDG_DATA_HOME/kmctl/opencode`` (or ``DIR/payload``
  with ``--dest``): ``opencode/kmctl.js`` copied, kmctl's two skills copied,
  okf's four skills downloaded at the okf-skills commit ``plugin.py`` pins,
  each skill's supporting files (its scripts and references) staged beside its
  ``SKILL.md``, and a ``wiring.json`` naming the kmctl version that staged it,
  the six skills and the two converted agents. The shim reads
  ``wiring.json``; ``kmctl doctor`` reads it the same way.
- Links ``payload/kmctl.js`` into ``$XDG_CONFIG_HOME/opencode/plugins/`` (or
  ``DIR/plugins`` with ``--dest``). Exactly one link: project and user scope
  together would load the plugin twice.

Install never clobbers a file it did not write: a staged path that already
holds different bytes is refused by name, except inside a payload an earlier
install already marked with its wiring.json - that payload is this install's
to replace, so re-running upgrades it. Re-running an unchanged install is
idempotent. It writes no ``opencode.json``; the shim registers the MCP servers
through the plugin API. ``--uninstall`` removes the link and the payload, and
nothing else.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import urllib.request
from pathlib import Path
from typing import Any

import yaml

from kmctl.plugin import (
    OKF_COMMIT,
    OKF_REPO,
    cli_version,
    xdg_config_home,
    xdg_data_home,
)

ROOT = Path(__file__).resolve().parent.parent
#: The shim and the sources the payload is staged from, in this checkout.
SHIM = ROOT / "opencode" / "kmctl.js"
KMCTL_SKILLS_DIR = ROOT / "packages" / "kmctl" / "apm" / ".apm" / "skills"
KMCTL_AGENTS_DIR = ROOT / "packages" / "kmctl" / "apm" / ".apm" / "agents"
#: kmctl's own skills and okf's agents, in the order the wiring names them.
KMCTL_SKILLS = ("decision-gaps", "write-docs")
OKF_SKILLS = ("okf", "validate", "backfill", "visualize")
AGENTS = ("bundle-weaver", "event-analyzer")
#: okf-skills' raw file base, as apm.yml pins it.
RAW_BASE = f"https://raw.githubusercontent.com/{OKF_REPO}"
#: okf-skills' git tree API base, which lists each skill's support files at the pin.
TREE_BASE = f"https://api.github.com/repos/{OKF_REPO}"
#: The front matter keys a converted agent drops: opencode takes the description,
#: the body and mode, and nothing else (name, model, effort, tools, color).
DROP_AGENT_KEYS = ("name", "model", "effort", "tools", "color")


def fetch(url: str) -> str:
    """The text at ``url``. Tests replace this; nothing else does."""
    with urllib.request.urlopen(url) as response:
        return response.read().decode()


def payload_root(dest: Path | None) -> Path:
    """Where the payload lands: ``dest/payload``, or the machine-local data folder."""
    if dest is not None:
        return dest / "payload"
    return xdg_data_home() / "kmctl" / "opencode"


def config_root(dest: Path | None) -> Path:
    """Where the plugin link lands: ``dest``, or the user's opencode config folder."""
    if dest is not None:
        return dest
    return xdg_config_home() / "opencode"


def _front_matter(text: str) -> tuple[dict[str, Any], str]:
    """The YAML front matter and the body of a markdown file."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.index("\n---\n", 4)
    return yaml.safe_load(text[4:end]) or {}, text[end + 5 :]


def convert_agent(name: str) -> dict[str, str]:
    """One package agent as a wiring entry: description kept, body as system."""
    front, body = _front_matter((KMCTL_AGENTS_DIR / f"{name}.md").read_text())
    description = str(front.get("description") or "").strip()
    return {"id": name, "description": description, "system": body.strip()}


def _skill_entry(name: str, text: str, skill_dir: Path) -> dict[str, str]:
    """One skill's SKILL.md ``text`` as a wiring entry: description from the front matter, body as content.

    opencode needs the body in ``content``. ``${CLAUDE_SKILL_DIR}`` is a Claude
    Code variable nothing in opencode defines, so it becomes the staged skill
    folder - the folder the skill's scripts and references live in.
    """
    front, body = _front_matter(text)
    content = body.strip().replace("${CLAUDE_SKILL_DIR}", str(skill_dir))
    return {
        "id": name,
        "name": name,
        "description": str(front.get("description") or "").strip(),
        "path": f"skills/{name}/SKILL.md",
        "content": content,
    }


def _payload_files() -> dict[Path, bytes]:
    """Every file the payload holds but wiring.json, by its path in the payload.

    It downloads okf's skills and writes nothing, so a failed download leaves
    the disk as it was.
    """
    files = {Path("kmctl.js"): SHIM.read_bytes()}
    for name in KMCTL_SKILLS:
        source_dir = KMCTL_SKILLS_DIR / name
        rel = Path("skills") / name
        files[rel / "SKILL.md"] = (source_dir / "SKILL.md").read_bytes()
        for reference in sorted((source_dir / "references").rglob("*")):
            if reference.is_file():
                files[rel / reference.relative_to(source_dir)] = reference.read_bytes()
    tree = json.loads(fetch(f"{TREE_BASE}/git/trees/{OKF_COMMIT}?recursive=1")).get(
        "tree", []
    )
    blobs = [e.get("path", "") for e in tree if e.get("type") == "blob"]
    for name in OKF_SKILLS:
        skill = f"skills/{name}/SKILL.md"
        support = [b for b in blobs if b.startswith(f"skills/{name}/") and b != skill]
        for path in (skill, *support):
            files[Path(path)] = fetch(f"{RAW_BASE}/{OKF_COMMIT}/{path}").encode()
    return files


def _wiring(payload: Path, files: dict[Path, bytes]) -> bytes:
    """The wiring.json for ``files`` staged at ``payload``, which the shim and doctor read."""
    skills = [
        _skill_entry(
            name,
            files[Path("skills") / name / "SKILL.md"].decode(),
            payload / "skills" / name,
        )
        for name in (*KMCTL_SKILLS, *OKF_SKILLS)
    ]
    wiring = {
        "kmctl_version": cli_version(),
        "okf_commit": OKF_COMMIT,
        "skills": skills,
        "agents": [convert_agent(n) for n in AGENTS],
    }
    return (json.dumps(wiring, indent=2) + "\n").encode()


def _write(target: Path, data: bytes, actions: list[str]) -> None:
    """Put ``data`` at ``target`` unless it already holds it, and record which."""
    if target.is_file() and target.read_bytes() == data:
        actions.append(f"ok: {target}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    actions.append(f"staged: {target}")


def _refuse_foreign_link(target: Path, link: Path) -> None:
    """Refuse when ``link`` exists and is not a symlink to ``target``.

    A symlink to somewhere else is not this install's, so it is refused by
    name like any other file. A dangling link pointing at ``target`` is this
    install's: staging the payload makes it live again.
    """
    if link.is_symlink():
        if link.resolve() != target.resolve():
            raise SystemExit(
                f"refusing to replace {link}; it is a symlink to somewhere else. "
                "Move it aside and re-run"
            )
    elif link.exists():
        raise SystemExit(
            f"refusing to overwrite non-symlink {link}; move it aside and re-run"
        )


def _symlink(target: Path, link: Path, actions: list[str]) -> None:
    """Point ``link`` at ``target`` unless it already does, and record which."""
    if link.is_symlink():
        actions.append(f"ok: {link}")
        return
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(target)
    actions.append(f"linked: {link} -> {target}")


def install(dest: Path | None = None) -> list[str]:
    """Stage the payload and link the shim; print nothing, return the actions.

    It writes nothing until every download is done and neither the link nor a
    staged path is something this install did not write, so a failed download
    or a refusal changes nothing. An earlier install's wiring.json marks the payload as this
    installer's own, so a re-run replaces what changed instead of refusing it.
    """
    payload = payload_root(dest)
    link = config_root(dest) / "plugins" / "kmctl.js"
    actions: list[str] = []
    marker = Path("wiring.json")
    owned = (payload / marker).is_file()
    _refuse_foreign_link(payload / "kmctl.js", link)
    files = _payload_files()
    wiring = _wiring(payload, files)

    if not owned:
        for rel, data in files.items():
            target = payload / rel
            if target.exists() and target.read_bytes() != data:
                raise SystemExit(
                    f"refusing to overwrite {target}; it holds bytes this install did not write. "
                    "Move it aside and re-run."
                )
        # The marker goes first on a first install, so one cut short while
        # writing is still this installer's to finish or remove.
        _write(payload / marker, wiring, actions)
    for rel, data in files.items():
        _write(payload / rel, data, actions)
    if owned:
        # Last on an upgrade: until every file is replaced, the old marker
        # keeps kmctl doctor calling the payload stale.
        _write(payload / marker, wiring, actions)

    _symlink(payload / "kmctl.js", link, actions)
    return actions


def uninstall(dest: Path | None = None) -> list[str]:
    """Remove the link and the payload install created, and nothing else."""
    payload = payload_root(dest)
    link = config_root(dest) / "plugins" / "kmctl.js"
    actions: list[str] = []

    if link.is_symlink():
        shim = payload / "kmctl.js"
        # resolve() reaches through a dangling link: one pointing at the
        # payload is removed with it, one pointing elsewhere is kept.
        if link.resolve() == shim.resolve():
            link.unlink()
            actions.append(f"unlinked: {link}")
        else:
            actions.append(f"kept: {link} (it does not point at this payload)")
    elif link.exists():
        actions.append(f"kept: {link} (not a symlink)")

    if payload.is_dir():
        if (payload / "wiring.json").is_file():
            shutil.rmtree(payload)
            actions.append(f"removed: {payload}")
        else:
            actions.append(f"kept: {payload} (no wiring.json; not this install's)")
    return actions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dest", metavar="DIR", help="install the payload and the link into DIR"
    )
    parser.add_argument(
        "--uninstall", action="store_true", help="remove what install created"
    )
    args = parser.parse_args(argv)
    # Absolute, because the link and the skill bodies hold the path.
    dest = Path(args.dest).expanduser().resolve() if args.dest else None
    actions = uninstall(dest) if args.uninstall else install(dest)
    for action in actions:
        print(action)
    return 0


if __name__ == "__main__":
    sys.exit(main())
