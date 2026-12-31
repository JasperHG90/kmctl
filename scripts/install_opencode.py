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
  ``SKILL.md``, and a ``wiring.json`` naming the six skills and the two
  converted agents. The shim reads ``wiring.json``; ``kmctl doctor`` reads it
  the same way.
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

from kmctl.plugin import OKF_COMMIT, OKF_REPO, xdg_config_home, xdg_data_home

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


def _skill_entry(name: str, source: Path, skill_dir: Path) -> dict[str, str]:
    """One skill as a wiring entry: description from the front matter, body as content.

    opencode needs the body in ``content``. ``${CLAUDE_SKILL_DIR}`` is a Claude
    Code variable nothing in opencode defines, so it becomes the staged skill
    folder - the folder the skill's scripts and references live in.
    """
    front, body = _front_matter(source.read_text())
    content = body.strip().replace("${CLAUDE_SKILL_DIR}", str(skill_dir))
    return {
        "id": name,
        "name": name,
        "description": str(front.get("description") or "").strip(),
        "path": f"skills/{name}/SKILL.md",
        "content": content,
    }


def _write(target: Path, data: bytes, actions: list[str], owned: bool) -> None:
    """Put ``data`` at ``target``; refuse different bytes unless ``owned``.

    ``owned`` says the payload root already holds an earlier install's
    wiring.json, so every staged path is this install's to replace: a re-run
    upgrades what changed instead of refusing it.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if target.read_bytes() == data:
            actions.append(f"ok: {target}")
            return
        if not owned:
            raise SystemExit(
                f"refusing to overwrite {target}; it holds bytes this install did not write. "
                "Move it aside and re-run."
            )
    target.write_bytes(data)
    actions.append(f"staged: {target}")


def _copy(source: Path, target: Path, actions: list[str], owned: bool) -> None:
    _write(target, source.read_bytes(), actions, owned)


def _text(target: Path, text: str, actions: list[str], owned: bool) -> None:
    _write(target, text.encode(), actions, owned)


def _symlink(target: Path, link: Path, actions: list[str]) -> None:
    """Point ``link`` at ``target``; replace only a link already pointing there.

    A symlink to somewhere else is not this install's, so it is refused by
    name like any other file. A dangling link pointing at ``target`` counts as
    already pointing there: re-staging the payload makes it live again.
    """
    link.parent.mkdir(parents=True, exist_ok=True)
    if link.is_symlink():
        if link.resolve() == target.resolve():
            actions.append(f"ok: {link}")
            return
        raise SystemExit(
            f"refusing to replace {link}; it is a symlink to somewhere else. "
            "Move it aside and re-run"
        )
    if link.exists():
        raise SystemExit(
            f"refusing to overwrite non-symlink {link}; move it aside and re-run"
        )
    link.symlink_to(target)
    actions.append(f"linked: {link} -> {target}")


def install(dest: Path | None = None) -> list[str]:
    """Stage the payload and link the shim; print nothing, return the actions."""
    payload = payload_root(dest)
    link = config_root(dest) / "plugins" / "kmctl.js"
    actions: list[str] = []
    # An earlier install's wiring.json marks the payload as this installer's
    # own, so a re-run replaces what changed instead of refusing it.
    owned = (payload / "wiring.json").is_file()

    _copy(SHIM, payload / "kmctl.js", actions, owned)

    skills: list[dict[str, str]] = []
    for name in KMCTL_SKILLS:
        source_dir = KMCTL_SKILLS_DIR / name
        skill_dir = payload / f"skills/{name}"
        _copy(source_dir / "SKILL.md", skill_dir / "SKILL.md", actions, owned)
        references = source_dir / "references"
        if references.is_dir():
            for reference in sorted(references.rglob("*")):
                if reference.is_file():
                    _copy(
                        reference,
                        skill_dir / reference.relative_to(source_dir),
                        actions,
                        owned,
                    )
        skills.append(_skill_entry(name, source_dir / "SKILL.md", skill_dir))
    tree = json.loads(fetch(f"{TREE_BASE}/git/trees/{OKF_COMMIT}?recursive=1")).get(
        "tree", []
    )
    for name in OKF_SKILLS:
        skill_dir = payload / f"skills/{name}"
        text = fetch(f"{RAW_BASE}/{OKF_COMMIT}/skills/{name}/SKILL.md")
        _text(skill_dir / "SKILL.md", text, actions, owned)
        for entry in tree:
            rel = entry.get("path", "")
            if (
                entry.get("type") == "blob"
                and rel.startswith(f"skills/{name}/")
                and rel != f"skills/{name}/SKILL.md"
            ):
                _text(
                    payload / rel,
                    fetch(f"{RAW_BASE}/{OKF_COMMIT}/{rel}"),
                    actions,
                    owned,
                )
        skills.append(_skill_entry(name, skill_dir / "SKILL.md", skill_dir))

    wiring = {
        "okf_commit": OKF_COMMIT,
        "skills": skills,
        "agents": [convert_agent(n) for n in AGENTS],
    }
    _text(payload / "wiring.json", json.dumps(wiring, indent=2) + "\n", actions, owned)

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
    dest = Path(args.dest) if args.dest else None
    actions = uninstall(dest) if args.uninstall else install(dest)
    for action in actions:
        print(action)
    return 0


if __name__ == "__main__":
    sys.exit(main())
