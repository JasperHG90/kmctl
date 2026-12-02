"""What kmctl's package ships for Antigravity, and what doctor reads of APM's Antigravity files (ADR 0020).

APM writes kmctl's skills, rules, SessionStart hook and both MCP servers for
Antigravity from the package's ``antigravity/`` sub-package. kmctl writes no
agents there and ships no Stop hook.

An install APM 0.33.0 made from kmctl up to v1.0.0 left okf's Stop handler in
``.agents/hooks.json`` with a path from the repository root, which agy runs
from ``.agents/`` and so fails at the end of every turn. APM 0.39 writes no
such handler, because kmctl now depends on okf's skill folders only, so
doctor reports the old handler and points at the one-time switch (ADR 0079).

Every function here prints nothing.
"""

import json
from pathlib import Path

from kmctl.plugin import (
    HOOK_COMMAND,
    HOOK_TIMEOUT,
    MCP_NAME,
    PluginError,
    is_inline_hook,
    is_script_hook,
    okf_server_current,
)

#: okf's Stop hook script as APM 0.33.0 deployed it for Antigravity, relative
#: to the repository.
OKF_STOP_SCRIPT = ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"
#: Where APM merges hooks for Antigravity, relative to the repository.
APM_HOOKS = Path(".agents") / "hooks.json"
#: okf's own Stop handler as APM 0.33.0 wrote it for Antigravity: a path from
#: the repository root, which fails because agy runs hooks in ``.agents/``.
APM_OKF_STOP = f'bash "{OKF_STOP_SCRIPT}"'
#: The fix for a piece APM writes from kmctl's package.
APM_FIX = "run apm install --target antigravity (kmctl's package must be in apm.yml)"


def package_hooks(harness: str) -> dict[str, object]:
    """The hooks.json kmctl's ``packages/kmctl/apm/HARNESS/`` sub-package ships, in Claude Code's format APM reads.

    Each runs the sub-package's ``kmctl-briefing.sh`` at SessionStart;
    Claude Code's handler also carries a description. Neither gets a Stop
    hook. The files in the package must equal these (the tests check it).
    """
    from kmctl.plugin import hook_entry

    def group(handler: dict[str, object]) -> list[dict[str, object]]:
        return [{"matcher": "*", "hooks": [handler]}]

    if harness == "claude":
        return {"hooks": {"SessionStart": group(hook_entry())}}
    start = {"type": "command", "command": HOOK_COMMAND, "timeout": HOOK_TIMEOUT}
    return {"hooks": {"SessionStart": group(start)}}


def _runs_okf_stop(handler: object) -> bool:
    """Whether a hooks.json handler is okf's own Stop handler as APM writes it."""
    return isinstance(handler, dict) and str(handler.get("command", "")).strip() == (
        APM_OKF_STOP
    )


def _apm_hooks_data(cwd: Path) -> dict[str, object] | None:
    """APM's hooks.json in ``cwd``, parsed; None when the file is missing.

    Raises
    ------
    PluginError
        When the file is not a JSON object.
    """
    path = cwd / APM_HOOKS
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        data = None
    if not isinstance(data, dict):
        raise PluginError(f"{APM_HOOKS.as_posix()} is not a JSON object")
    return data


def _okf_handlers(data: dict[str, object]) -> bool:
    """Whether any handler in a parsed hooks.json runs okf's Stop check script."""
    return any(
        _runs_okf_stop(handler)
        for events in data.values()
        if isinstance(events, dict)
        for handlers in events.values()
        if isinstance(handlers, list)
        for handler in handlers
    )


def apm_okf_stop_present(cwd: Path) -> bool:
    """Whether APM's hooks.json in ``cwd`` still runs okf's Stop check as APM 0.33.0 wrote it, which never works there.

    Only a handler whose command is APM 0.33.0's, which runs the script by a
    path from the repository root, counts.

    Raises
    ------
    PluginError
        When the file is not a JSON object, which agy cannot load either.
    """
    data = _apm_hooks_data(cwd)
    return data is not None and _okf_handlers(data)


def _flat_commands(data: dict[str, object], event: str) -> list[str]:
    """The commands of every ``event`` handler in a parsed Antigravity hooks.json."""
    return [
        str(handler.get("command", ""))
        for events in data.values()
        if isinstance(events, dict)
        for handler in events.get(event, [])
        if isinstance(handler, dict)
    ]


def _start_commands(cwd: Path) -> list[str]:
    """The SessionStart commands in APM's ``.agents/hooks.json`` in ``cwd``; none when it is missing or not a JSON object."""
    try:
        data = _apm_hooks_data(cwd)
    except PluginError:
        return []
    return [] if data is None else _flat_commands(data, "SessionStart")


def kmctl_start_commands(cwd: Path) -> list[str]:
    """The kmctl SessionStart commands in APM's ``.agents/hooks.json`` in ``cwd``, script or inline."""
    return [c for c in _start_commands(cwd) if is_script_hook(c) or is_inline_hook(c)]


def hook_present(cwd: Path) -> bool:
    """Whether APM's ``.agents/hooks.json`` in ``cwd`` runs kmctl's briefing script at SessionStart."""
    return any(is_script_hook(c) for c in _start_commands(cwd))


def inline_hook_present(cwd: Path) -> bool:
    """Whether APM's ``.agents/hooks.json`` in ``cwd`` holds the inline hook APM 0.33.0 installed from kmctl up to v1.0.0."""
    return any(is_inline_hook(c) for c in _start_commands(cwd))


def mcp_present(cwd: Path) -> bool:
    """Whether ``.agents/mcp_config.json`` in ``cwd`` declares okf's server as kmctl's package does."""
    path = cwd / ".agents" / "mcp_config.json"
    try:
        servers = json.loads(path.read_text(encoding="utf-8")).get("mcpServers")
    except (OSError, ValueError, AttributeError):
        return False
    return isinstance(servers, dict) and okf_server_current(servers.get(MCP_NAME))
