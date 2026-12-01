"""What kmctl's package ships for Antigravity, and the one APM gap ``kmctl update`` closes (ADR 0020).

APM 0.33.0 writes kmctl's skills, rules, SessionStart hook and both MCP
servers for Antigravity from the package's ``antigravity/`` sub-package
(spike:apm-hands-back/1, /2). kmctl writes no agents there and ships no
Stop hook.

One gap is APM's, not kmctl's to hide: APM writes okf's Stop handler into
``.agents/hooks.json`` with a path from the repository root, but agy runs
hooks in ``.agents/``, so it fails at the end of every turn
(spike:kmctl-thin-cli/2). ``kmctl update``, run after ``apm install``, takes
that one handler out (``drop_apm_okf_stop``), and ``kmctl doctor`` reports
it when it is back. Drop this step when APM writes agy hook paths relative
to ``.agents/``, or okf ships hooks in agy's format.

Every function here prints nothing.
"""

import json
from pathlib import Path

from kmctl.plugin import (
    HOOK_TIMEOUT,
    MCP_NAME,
    PluginError,
    okf_server_current,
)

#: The command of the package's Antigravity SessionStart hook. Antigravity fails a hook whose stdout is not
#: JSON, so it prints ``{}`` and exits 0 when kmctl is missing or fails (I1).
HOOK_COMMAND = (
    "command -v kmctl >/dev/null 2>&1 || { echo '{}'; exit 0; }; "
    "out=$(kmctl briefing --format antigravity 2>/dev/null) "
    "&& printf '%s\\n' \"$out\" || echo '{}'; exit 0"
)
#: okf's Stop hook script as APM deploys it for Antigravity, relative to the
#: repository.
OKF_STOP_SCRIPT = ".agents/hooks/okf-skills/hooks/okf-stop-check.sh"
#: Where APM merges hooks for Antigravity, relative to the repository.
APM_HOOKS = Path(".agents") / "hooks.json"
#: okf's own Stop handler as APM 0.33.0 writes it for Antigravity: a path from
#: the repository root, which fails because agy runs hooks in ``.agents/``.
APM_OKF_STOP = f'bash "{OKF_STOP_SCRIPT}"'
#: The fix for APM's okf Stop handler in ``.agents/hooks.json``.
FIX = "run kmctl update"
#: The fix for a piece APM writes from kmctl's package.
APM_FIX = (
    "run apm install --target antigravity (kmctl's package must be in apm.yml), "
    "then kmctl update"
)


def package_hooks(harness: str) -> dict[str, object]:
    """The hooks.json kmctl's ``packages/kmctl/apm/HARNESS/`` sub-package ships, in Claude Code's format APM reads.

    Claude Code gets the briefing's SessionStart hook and Antigravity
    ``HOOK_COMMAND``; neither gets a Stop hook. The files in the package must
    equal these (the tests check it).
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
    """Whether APM's hooks.json in ``cwd`` still runs okf's Stop check, which never works there.

    It reads the file as ``drop_apm_okf_stop`` does, so only a handler whose
    command runs the script counts.

    Raises
    ------
    PluginError
        When the file is not a JSON object, which install leaves alone and
        agy cannot load either.
    """
    data = _apm_hooks_data(cwd)
    return data is not None and _okf_handlers(data)


def drop_apm_okf_stop(cwd: Path) -> bool:
    """Take okf's Stop handlers out of APM's hooks.json in ``cwd``; return whether any went.

    APM writes okf's handler with a path from the repository root, but agy
    runs it in ``.agents/``, so it fails at the end of every turn. A named
    hook left with no handlers is dropped; every other hook and key stays.
    A file that is missing or not a JSON object is left alone.
    """
    path = cwd / APM_HOOKS
    try:
        data = _apm_hooks_data(cwd)
    except PluginError:
        return False
    if data is None:
        return False
    changed = False
    for name, events in list(data.items()):
        if not isinstance(events, dict):
            continue
        dropped = False
        for event, handlers in list(events.items()):
            if not isinstance(handlers, list):
                continue
            kept = [h for h in handlers if not _runs_okf_stop(h)]
            if len(kept) != len(handlers):
                dropped = True
                if kept:
                    events[event] = kept
                else:
                    del events[event]
        if dropped and not events:
            del data[name]
        changed = changed or dropped
    if changed:
        path.write_text(_json(data), encoding="utf-8")
    return changed


def _json(data: dict[str, object]) -> str:
    return json.dumps(data, indent=2) + "\n"


def _flat_commands(data: dict[str, object], event: str) -> list[str]:
    """The commands of every ``event`` handler in a parsed Antigravity hooks.json."""
    return [
        str(handler.get("command", ""))
        for events in data.values()
        if isinstance(events, dict)
        for handler in events.get(event, [])
        if isinstance(handler, dict)
    ]


def hook_present(cwd: Path) -> bool:
    """Whether APM's ``.agents/hooks.json`` in ``cwd`` holds the package's SessionStart hook."""
    try:
        data = _apm_hooks_data(cwd)
    except PluginError:
        return False
    if data is None:
        return False
    return HOOK_COMMAND in _flat_commands(data, "SessionStart")


def mcp_present(cwd: Path) -> bool:
    """Whether ``.agents/mcp_config.json`` in ``cwd`` declares okf's server as kmctl's package does."""
    path = cwd / ".agents" / "mcp_config.json"
    try:
        servers = json.loads(path.read_text(encoding="utf-8")).get("mcpServers")
    except (OSError, ValueError, AttributeError):
        return False
    return isinstance(servers, dict) and okf_server_current(servers.get(MCP_NAME))
