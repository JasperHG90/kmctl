"""kmctl's Hermes plugin: the briefing in a new session's prompt, and kmctl's skills (ADR 0091).

``hermes plugins install JasperHG90/kmctl/packages/kmctl/apm`` installs this
folder, so the skills are the ones APM installs, not copies. A plugin like this
one cannot bring MCP servers; docs/how-to/install-kmctl-in-hermes.md adds them.
"""

from __future__ import annotations

import logging
import os
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

#: Seconds the briefing may take, as in kmctl's other session hooks.
TIMEOUT = 10


def briefing(session_info: Mapping[str, Any]) -> str:
    """Return ``kmctl briefing`` for the session's repository, or "" when there is none to give.

    Hermes also runs chats that have nothing to do with a repository, so only a
    folder with an .okf/ bundle in it or above it gets one. A missing, failing or
    slow kmctl adds nothing and never breaks the session (invariant I1).
    """
    cwd = session_info.get("cwd")
    if not cwd:
        return ""
    folder = Path(cwd)
    # kmctl briefing would find this folder too, but the last line names it, and
    # without one a session gets nothing rather than the advice to run kmctl init.
    root = next((p for p in (folder, *folder.parents) if (p / ".okf").is_dir()), None)
    if root is None:
        return ""
    # Hermes points PYTHONPATH at its own packages, which crash kmctl's Python.
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    try:
        result = subprocess.run(
            ["kmctl", "briefing", "--path", str(root)],
            capture_output=True,
            check=True,
            env=env,
            text=True,
            timeout=TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError) as error:
        logger.warning("no kmctl briefing: %s", error)
        return ""
    text = result.stdout.strip()
    if not text:
        return ""
    # Hermes runs every MCP server from one shared process, not in this folder.
    return (
        f"{text}\n"
        f"In Hermes, pass path={root} to each of kmctl's MCP tools. With no okf "
        "server for this repository, read its .okf/ files directly."
    )


def register(ctx: Any) -> None:
    """Add the briefing section and every skill in this package."""
    ctx.register_system_prompt_section("kmctl.briefing", briefing)
    skills = Path(__file__).parent / ".apm" / "skills"
    for skill in sorted(skills.glob("*/SKILL.md")):
        ctx.register_skill(skill.parent.name, skill)
