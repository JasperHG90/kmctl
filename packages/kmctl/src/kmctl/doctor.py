"""Check that kmctl's tools, its installed package and the ``kmctl init`` files are in place.

``run_doctor`` returns one ``Check`` per thing it looked at and prints
nothing, so the CLI, the tests and the CI action can all call it. It reads
files and runs one command, APM's ``--version`` at the pinned release from
uv's cache (``uv tool run --offline``), which opens no connection and writes
nothing (spike:kmctl-doctor/4). It never runs ``claude plugin list``: that
command goes online and writes ``.claude.json``, so the old claude plugin is
read from ``enabledPlugins`` in the settings files instead. Only with
``online`` does it fetch okf's MCP script URL.

It finds the harnesses installed here from what an install leaves, never
from what is missing: the targets in apm.yml, the paths apm.lock.yaml lists
for the kmctl package and its sub-packages, the kmctl hook or an old kmctl
plugin in settings.json, ``.agents/plugins/kmctl/`` and OpenCode's briefing
plugin. Any one marks the harness, so a deleted piece is reported by name
instead of hiding the harness. A skill in ``.agents/skills/``, which serves
both Antigravity and OpenCode, marks neither.
"""

import hashlib
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from kmctl import antigravity, opencode
from kmctl.plugin import (
    APM_CLI,
    HARNESSES,
    KMCTL_MCP_NAME,
    MCP_NAME,
    OLD_PLUGIN,
    PACKAGE_PATHS,
    Lock,
    LockDependency,
    PluginError,
    Scope,
    apm_dir,
    apm_entries,
    apm_root,
    cli_version,
    harnesses_marked,
    harnesses_of_path,
    hook_entry,
    is_okf_server,
    kmctl_files,
    kmctl_hooks,
    kmctl_package,
    kmctl_server_current,
    new_entry,
    okf_mcp_url,
    other_okf_server,
    package_ref,
    read_json,
    read_lock,
    read_manifest,
    settings_path,
    shown_path,
    user_mcp_file,
)

#: The command doctor runs to see that APM runs at the pinned release without the network.
APM_VERSION_ARGS = ("tool", "run", "--offline", "--from", APM_CLI, "apm", "--version")
#: The claude plugins the install route before ADR 0014 enabled.
OLD_PLUGINS = (OLD_PLUGIN, "okf@scaccogatto")
#: Where APM's lock names okf's skills package.
OKF_REPO = "scaccogatto/okf-skills"
#: The folder each harness's files go in, relative to the repository; OpenCode's
#: skills go in Antigravity's ``.agents/skills/`` (``harnesses_of_path``).
FOLDERS = {"claude": ".claude", "antigravity": ".agents", "opencode": ".opencode"}
#: The agy CLI settings file under HOME that lists the trusted folders.
AGY_SETTINGS = Path(".gemini") / "antigravity-cli" / "settings.json"
TRUST_FIX = 'run agy in this folder and choose "Yes, I trust this folder"'
#: The steps ``remove_old_plugin`` runs for kmctl@kmctl at user scope
#: (spike:apm-only-install/7); ``kmctl plugin patch --scope user`` refuses
#: without a user-scope lock, so a project-scope run names these instead.
USER_PLUGIN_FIX = (
    f"run claude plugin uninstall {OLD_PLUGIN} --scope user, "
    "claude plugin prune --scope user --yes, "
    "claude plugin marketplace remove kmctl --scope user"
)
UV_FIX = "install uv (https://docs.astral.sh/uv/)"
#: The most problems one check line names before it counts the rest.
SHOWN_PROBLEMS = 5
#: Seconds the offline APM run and the --online fetch may take.
TIMEOUT = 60


Status = Literal["ok", "warn", "fail"]


@dataclass(frozen=True)
class Check:
    """One thing doctor looked at and what it found.

    Attributes
    ----------
    id : str
        A stable dotted name, such as ``dep.uv`` or ``claude.hook``.
    harness : str | None
        The harness the check belongs to, or None for one that serves all.
    status : Status
        ``ok`` when it passed, ``fail`` when something is wrong, ``warn`` when
        doctor cannot tell whether it matters here: a harness's CLI that this
        person may not use, or trust doctor cannot see. A warning fails nothing.
    detail : str
        What doctor found; for a failure or a warning, what is wrong.
    fix : str | None
        For a failure or a warning, the instruction that fixes it, usually
        ``run kmctl ...``; None when the check passed.
    """

    id: str
    harness: str | None
    status: Status
    detail: str
    fix: str | None = None

    @property
    def ok(self) -> bool:
        """Whether the check did not fail; a warning is ok."""
        return self.status != "fail"


@dataclass(frozen=True)
class DoctorResult:
    """Every check doctor ran, in the order it prints them.

    Attributes
    ----------
    ok : bool
        Whether no check failed; warnings do not count.
    checks : list[Check]
        The checks.
    """

    ok: bool
    checks: list[Check]


def _pass(cid: str, harness: str | None, detail: str) -> Check:
    """A passed check."""
    return Check(cid, harness, "ok", detail)


def _fail(cid: str, harness: str | None, detail: str, fix: str) -> Check:
    """A failed check with its fix."""
    return Check(cid, harness, "fail", detail, fix)


def _warn(cid: str, harness: str | None, detail: str, fix: str) -> Check:
    """A warning with its fix; it fails nothing."""
    return Check(cid, harness, "warn", detail, fix)


def _suffix(scope: Scope) -> str:
    """The flag a fix adds so it acts at ``scope``."""
    return " --scope user" if scope == "user" else ""


def _install_fix(harness: str, scope: Scope) -> str:
    """The commands that put back a missing piece APM installs for ``harness`` (ADR 0021)."""
    g = " -g" if scope == "user" else ""
    return (
        f"run apm install{g} --target {harness} (kmctl's package must be in "
        f"apm.yml), then kmctl plugin patch{_suffix(scope)}"
    )


def _update_fix(harness: str, scope: Scope) -> str:
    """The steps that bring ``harness``'s install to this kmctl's version.

    They give the whole entry, because a move across ``LAST_ROOT_RELEASE``
    changes its path as well as its ref (ADR 0045).
    """
    g = " -g" if scope == "user" else ""
    return (
        f"set kmctl's entry in apm.yml to {json.dumps(new_entry())}, run apm install{g} "
        f"--target {harness}, then kmctl plugin patch{_suffix(scope)}"
    )


def _load(path: Path) -> tuple[dict[str, Any], str | None]:
    """The JSON object in ``path`` (empty when missing), and why it could not be read, if so."""
    try:
        return read_json(path), None
    except PluginError:
        return {}, "is not a JSON object"


# Which harnesses are here -------------------------------------------------------


def _manifest_targets(cwd: Path, scope: Scope) -> list[str]:
    """The ``targets`` of the apm.yml that names kmctl's package, or none."""
    try:
        data = read_manifest(apm_dir(cwd, scope) / "apm.yml")
    except PluginError:
        return []
    names_kmctl = any(
        isinstance(e, dict) and e.get("path") in PACKAGE_PATHS
        for e in apm_entries(data)
    )
    targets = data.get("targets") if names_kmctl else None
    if isinstance(targets, str):
        return [targets]
    return [str(t) for t in targets] if isinstance(targets, list) else []


def _settings_files(cwd: Path, scope: Scope) -> list[Path]:
    """The Claude Code settings files that can enable a plugin at ``scope``."""
    if scope == "user":
        return [settings_path(cwd, scope)]
    return [settings_path(cwd, scope), cwd / ".claude" / "settings.local.json"]


def _old_plugins(
    cwd: Path, scope: Scope, files: list[Path] | None = None
) -> list[tuple[Path, str]]:
    """Each (settings file, plugin) where an old claude plugin is enabled.

    ``files`` defaults to ``_settings_files``, the files that mark a harness at
    ``scope``.
    """
    found = []
    for path in _settings_files(cwd, scope) if files is None else files:
        enabled = _load(path)[0].get("enabledPlugins")
        if isinstance(enabled, dict):
            found += [(path, p) for p in OLD_PLUGINS if enabled.get(p) is True]
    return found


def _kmctl_mark(cwd: Path, scope: Scope, harness: str) -> bool:
    """Whether a piece kmctl itself writes for ``harness`` is there: the hook, the old kmctl plugin, or the plugin folder."""
    if harness == "claude":
        old = any(name == OLD_PLUGIN for _, name in _old_plugins(cwd, scope))
        return bool(kmctl_hooks(settings_path(cwd, scope)) or old)
    if harness == "opencode":
        return (cwd / opencode.PLUGIN).exists()
    return antigravity.plugin_dir(cwd).exists()


def harnesses_found(cwd: Path, scope: Scope = "project") -> list[str]:
    """The harnesses kmctl is installed for at ``scope``, from what an install leaves.

    Antigravity and OpenCode are patched per repository only, so at user
    scope only ``claude`` can be found. apm.yml's ``targets`` count only when the lock
    lists no kmctl package: a target in apm.yml may be one other packages
    use, so once the lock exists it is the record of where kmctl's package
    went.
    """
    package = kmctl_files(read_lock(cwd, scope))
    targets = _manifest_targets(cwd, scope) if package is None else []
    deployed = harnesses_marked(package.deployed_files) if package else set()
    return [
        h
        for h in HARNESSES
        if not (h != "claude" and scope == "user")
        and (h in targets or h in deployed or _kmctl_mark(cwd, scope, h))
    ]


# Tools -------------------------------------------------------------------------


def _tool(cid: str, name: str, harness: str | None, fix: str) -> Check:
    """Whether ``name`` is on PATH.

    A harness's CLI (``harness`` set) only warns when missing: doctor never
    runs it, and the harnesses installed here are shared by everyone on the
    repository, so it cannot tell whether this person uses that one.
    """
    found = shutil.which(name)
    if found is None and harness is None:
        return _fail(cid, harness, f"{name} is not on PATH", fix)
    if found is None:
        detail = (
            f"{name} is not on PATH (needed only by someone who uses {harness}, "
            "which is installed here)"
        )
        return _warn(cid, harness, detail, fix)
    return _pass(cid, harness, found)


def _apm(cwd: Path) -> Check:
    """Whether APM at the pinned release runs from uv's cache, without the network."""
    pinned = APM_CLI.split("==")[1]
    fetch = f"run uvx --from {APM_CLI} apm --version, which downloads it once"
    uv = shutil.which("uv")
    if uv is None:
        return _fail("dep.apm", None, "uv is not on PATH, so APM cannot run", UV_FIX)
    try:
        proc = subprocess.run(
            [uv, *APM_VERSION_ARGS],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
            timeout=TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return _fail("dep.apm", None, f"APM {pinned} did not run ({error})", fetch)
    if proc.returncode != 0:
        return _fail("dep.apm", None, f"APM {pinned} is not in uv's cache", fetch)
    said = (proc.stdout.strip().splitlines() or [pinned])[0]
    return _pass("dep.apm", None, f"APM runs from uv's cache: {said}")


def _dependencies(cwd: Path, found: list[str]) -> list[Check]:
    """uv, git and APM always; claude and agy for the harnesses found."""
    checks = [
        _tool("dep.uv", "uv", None, UV_FIX),
        _tool("dep.git", "git", None, "install git (https://git-scm.com/downloads)"),
        _apm(cwd),
    ]
    if "claude" in found:
        checks.append(
            _tool(
                "dep.claude",
                "claude",
                "claude",
                "install Claude Code (https://code.claude.com/docs/en/setup)",
            )
        )
    if "antigravity" in found:
        checks.append(
            _tool(
                "dep.agy",
                "agy",
                "antigravity",
                "install the Antigravity CLI so agy is on PATH",
            )
        )
    if "opencode" in found:
        checks.append(
            _tool(
                "dep.opencode",
                "opencode",
                "opencode",
                "install OpenCode (https://opencode.ai/docs/)",
            )
        )
    return checks


# kmctl init --------------------------------------------------------------------


def _init(cwd: Path) -> list[Check]:
    """Whether ``kmctl init`` has set the repository up."""
    checks = []
    for cid, rel in (("init.okf", ".okf/index.md"), ("init.docs", "docs/README.md")):
        if (cwd / rel).is_file():
            checks.append(_pass(cid, None, f"{rel} exists"))
        else:
            checks.append(_fail(cid, None, f"{rel} is missing", "run kmctl init"))
    return checks


# The lock and the files APM deployed ----------------------------------------------


def _lock(cwd: Path, scope: Scope, harness: str) -> tuple[Check, Lock | None]:
    """The ``HARNESS.lock`` check, and the parsed lock when it names kmctl's package."""
    cid = f"{harness}.lock"
    path = apm_dir(cwd, scope) / "apm.lock.yaml"
    shown = shown_path(path, cwd)
    install = _install_fix(harness, scope)
    if not path.is_file():
        return _fail(cid, harness, f"{shown} is missing", install), None
    lock = read_lock(cwd, scope)
    if lock is None:
        return _fail(cid, harness, f"{shown} does not parse", install), None
    package = kmctl_package(lock)
    if package is None:
        detail = f"{shown} does not name kmctl's package"
        return _fail(cid, harness, detail, install), None
    if package.resolved_ref != package_ref():
        detail = (
            f"{shown} has kmctl's package at {package.resolved_ref}, this kmctl "
            f"is {cli_version()}"
        )
        return _fail(cid, harness, detail, _update_fix(harness, scope)), lock
    return _pass(cid, harness, f"{shown} has kmctl's package at {package_ref()}"), lock


def _sha256(path: Path) -> str:
    """``path``'s hash in apm.lock.yaml's form, sha256:HEX."""
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _deployed(
    cwd: Path,
    scope: Scope,
    harness: str,
    cid: str,
    what: str,
    package: LockDependency | None,
    skip: frozenset[str] = frozenset(),
) -> Check:
    """Whether every file the lock lists for ``package`` for ``harness`` is there unchanged.

    ``skip`` names files kmctl rewrites after APM, such as OpenCode's agents,
    which ``opencode.agents`` checks instead.
    """
    install = _install_fix(harness, scope)
    folder = FOLDERS[harness]
    if package is None:
        return _fail(cid, harness, f"apm.lock.yaml does not list {what}", install)
    root = apm_root(cwd, scope)
    paths = [
        p
        for p in package.deployed_files
        if harness in harnesses_of_path(p) and p not in skip
    ]
    if not paths:
        detail = f"apm.lock.yaml lists no {what} files under {folder}/"
        return _fail(cid, harness, detail, install)
    wrong = []
    for rel in paths:
        target = root / rel
        if not target.exists():
            wrong.append(f"{rel} is missing")
        elif (
            rel in package.deployed_file_hashes
            and target.is_file()
            and _sha256(target) != package.deployed_file_hashes[rel]
        ):
            wrong.append(f"{rel} differs from apm.lock.yaml")
    if wrong:
        shown = wrong[:SHOWN_PROBLEMS]
        if len(wrong) > SHOWN_PROBLEMS:
            shown.append(f"and {len(wrong) - SHOWN_PROBLEMS} more")
        return _fail(cid, harness, ", ".join(shown), install)
    return _pass(cid, harness, f"{len(paths)} {what} paths match apm.lock.yaml")


def _okf_package(lock: Lock | None) -> LockDependency | None:
    """okf-skills' entry in the lock, or None."""
    for dep in lock.dependencies if lock else []:
        if dep.repo_url == OKF_REPO:
            return dep
    return None


# Claude Code -------------------------------------------------------------------


def _claude_hook(cwd: Path, scope: Scope) -> Check:
    """Whether settings.json holds exactly the SessionStart hook kmctl's package ships."""
    path = settings_path(cwd, scope)
    shown = shown_path(path, cwd)
    install = _install_fix("claude", scope)
    _, broken = _load(path)
    if broken:
        return _fail("claude.hook", "claude", f"{shown} {broken}", f"fix {shown}")
    hooks = kmctl_hooks(path)
    if hooks == [hook_entry()]:
        detail = f"{shown} holds the SessionStart hook kmctl's package ships"
        return _pass("claude.hook", "claude", detail)
    if not hooks:
        detail = f"the kmctl SessionStart hook is missing from {shown}"
        return _fail("claude.hook", "claude", detail, install)
    detail = (
        f"the kmctl SessionStart hook in {shown} is not the one kmctl's package ships"
    )
    return _fail("claude.hook", "claude", detail, _update_fix("claude", scope))


def _claude_mcp(cwd: Path, scope: Scope) -> Check:
    """Whether okf's MCP server is declared for Claude Code: a bundle server, or another, that runs okf's script.

    okf declares its own server under the name kmctl gives it, so a
    ``bundle`` that runs okf's script passes whether or not it is kmctl's
    launcher; only one that runs no okf script is not okf's.
    """
    path = cwd / ".mcp.json" if scope == "project" else user_mcp_file()
    shown = shown_path(path, cwd)
    data, broken = _load(path)
    if broken:
        return _fail("claude.okf-mcp", "claude", f"{shown} {broken}", f"fix {shown}")
    servers = data.get("mcpServers")
    own = servers.get(MCP_NAME) if isinstance(servers, dict) else None
    if is_okf_server(own):
        detail = f"{shown} declares okf's MCP server {MCP_NAME}"
        return _pass("claude.okf-mcp", "claude", detail)
    other = other_okf_server(servers)
    if other is not None:
        detail = f"{shown} declares okf's MCP server as {other!r}"
        return _pass("claude.okf-mcp", "claude", detail)
    if own is not None:
        # APM skips a server that is already configured, so this one must go first.
        detail = f"okf's MCP server {MCP_NAME} in {shown} is not the one kmctl's package declares"
        remove = (
            f"take {MCP_NAME} out of {shown}"
            if scope == "project"
            else f"run claude mcp remove {MCP_NAME} --scope user"
        )
        fix = f"{remove}, then {_install_fix('claude', scope)}"
        return _fail("claude.okf-mcp", "claude", detail, fix)
    detail = f"okf's MCP server {MCP_NAME} is missing from {shown}"
    return _fail("claude.okf-mcp", "claude", detail, _install_fix("claude", scope))


def _kmctl_mcp(cid: str, harness: str, path: Path, cwd: Path, fix: str) -> Check:
    """Whether the MCP file at ``path`` declares kmctl's own server as kmctl's package does at this release."""
    shown = shown_path(path, cwd)
    data, broken = _load(path)
    if broken:
        return _fail(cid, harness, f"{shown} {broken}", f"fix {shown}")
    servers = data.get("mcpServers")
    own = servers.get(KMCTL_MCP_NAME) if isinstance(servers, dict) else None
    if kmctl_server_current(own):
        return _pass(cid, harness, f"{shown} runs kmctl mcp at {package_ref()}")
    if own is not None:
        # APM skips a server that is already configured, so this one must go first.
        detail = (
            f"kmctl's MCP server {KMCTL_MCP_NAME} in {shown} is not the one kmctl's "
            "package declares at this release"
        )
        return _fail(
            cid, harness, detail, f"take {KMCTL_MCP_NAME} out of {shown}, then {fix}"
        )
    detail = f"kmctl's MCP server {KMCTL_MCP_NAME} is missing from {shown}"
    return _fail(cid, harness, detail, fix)


def _claude_kmctl_mcp(cwd: Path, scope: Scope) -> Check:
    """Whether kmctl's own MCP server is declared for Claude Code as kmctl's package declares it."""
    path = cwd / ".mcp.json" if scope == "project" else user_mcp_file()
    return _kmctl_mcp(
        "claude.kmctl-mcp", "claude", path, cwd, _install_fix("claude", scope)
    )


def _old_plugin_fix(path: Path, names: list[str], cwd: Path, scope: Scope) -> str:
    """The fix for the old plugins ``names`` enabled in settings file ``path``."""
    user = settings_path(cwd, "user")
    if OLD_PLUGIN in names:
        if scope == "project" and path == user:
            return USER_PLUGIN_FIX
        return f"run kmctl plugin patch{_suffix(scope)}"
    # The install removes okf only as kmctl@kmctl's dependency; on its own it
    # needs its own uninstall, at the scope of the file that enables it.
    at = (
        "user"
        if path == user
        else "local"
        if path.name == "settings.local.json"
        else "project"
    )
    return f"run claude plugin uninstall {names[0]} --scope {at}"


def _claude_old_plugin(cwd: Path, scope: Scope) -> Check:
    """Whether a settings file still enables the claude plugin route before ADR 0014.

    At project scope it also reads the user settings.json: a plugin enabled
    there loads in this repository too. That file does not mark the harness
    here (``_kmctl_mark``).
    """
    files = _settings_files(cwd, scope)
    if scope == "project":
        files.append(settings_path(cwd, "user"))
    # In HOME without CLAUDE_CONFIG_DIR the project file is the user file.
    found = _old_plugins(cwd, scope, list(dict.fromkeys(files)))
    if not found:
        detail = f"no settings file enables {' or '.join(OLD_PLUGINS)}"
        return _pass("claude.old-plugin", "claude", detail)
    named = ", ".join(f"{name} in {shown_path(path, cwd)}" for path, name in found)
    by_file: dict[Path, list[str]] = {}
    for path, name in found:
        by_file.setdefault(path, []).append(name)
    fixes = list(
        dict.fromkeys(
            _old_plugin_fix(path, names, cwd, scope) for path, names in by_file.items()
        )
    )
    return _fail(
        "claude.old-plugin",
        "claude",
        f"the old claude plugin is enabled: {named}",
        ", then ".join(fixes),
    )


# Antigravity -------------------------------------------------------------------


def _antigravity_plugin(cwd: Path) -> Check:
    """Whether every file under .agents/plugins/kmctl/ is the one this kmctl writes."""
    cid = "antigravity.plugin"
    shown = antigravity.PLUGIN_PATH.as_posix()
    try:
        problems = antigravity.plugin_problems(cwd)
    except PluginError as error:
        detail, _, fix = str(error).rpartition("; ")
        if not detail:
            detail, fix = fix, antigravity.FIX
        return _fail(cid, "antigravity", detail, fix)
    if not antigravity.plugin_dir(cwd).is_dir():
        return _fail(cid, "antigravity", f"{shown}/ is missing", antigravity.FIX)
    if problems:
        shown_problems = problems[:SHOWN_PROBLEMS]
        if len(problems) > SHOWN_PROBLEMS:
            shown_problems.append(f"and {len(problems) - SHOWN_PROBLEMS} more")
        return _fail(cid, "antigravity", ", ".join(shown_problems), antigravity.FIX)
    return _pass(cid, "antigravity", f"{shown}/ holds what this kmctl writes")


def _antigravity_hook(cwd: Path) -> Check:
    """Whether APM's .agents/hooks.json holds the SessionStart hook and okf Stop check kmctl's package ships."""
    shown = antigravity.APM_HOOKS.as_posix()
    if antigravity.hook_present(cwd):
        detail = f"{shown} holds kmctl's SessionStart hook and okf's Stop check"
        return _pass("antigravity.hook", "antigravity", detail)
    detail = f"{shown} lacks kmctl's SessionStart hook or okf's Stop check"
    return _fail("antigravity.hook", "antigravity", detail, antigravity.APM_FIX)


def _antigravity_apm_hooks(cwd: Path) -> Check:
    """Whether APM's hooks.json no longer runs okf's Stop check, which fails in agy."""
    shown = antigravity.APM_HOOKS.as_posix()
    cid = "antigravity.apm-hooks"
    try:
        present = antigravity.apm_okf_stop_present(cwd)
    except PluginError:
        detail = f"{shown} is not a JSON object, so agy cannot load its hooks"
        fix = f"repair {shown} by hand, then {antigravity.FIX}"
        return _fail(cid, "antigravity", detail, fix)
    if present:
        detail = (
            f"{shown} still runs okf-stop-check.sh, which fails at the end of every "
            "turn in Antigravity"
        )
        return _fail(cid, "antigravity", detail, antigravity.FIX)
    return _pass(cid, "antigravity", f"{shown} runs no okf Stop check")


def _antigravity_mcp(cwd: Path) -> Check:
    """Whether APM's .agents/mcp_config.json declares okf's MCP server as kmctl's package does."""
    shown = ".agents/mcp_config.json"
    if antigravity.mcp_present(cwd):
        detail = f"{shown} declares okf's MCP server {MCP_NAME}"
        return _pass("antigravity.okf-mcp", "antigravity", detail)
    detail = (
        f"{shown} is missing okf's MCP server {MCP_NAME} as kmctl's package declares it"
    )
    return _fail("antigravity.okf-mcp", "antigravity", detail, antigravity.APM_FIX)


def _antigravity_kmctl_mcp(cwd: Path) -> Check:
    """Whether APM's .agents/mcp_config.json declares kmctl's own MCP server as kmctl's package does."""
    return _kmctl_mcp(
        "antigravity.kmctl-mcp",
        "antigravity",
        cwd / ".agents" / "mcp_config.json",
        cwd,
        antigravity.APM_FIX,
    )


def _antigravity_trust(cwd: Path) -> Check | None:
    """Whether agy trusts this repository; None when agy is not on PATH, which dep.agy reports."""
    if shutil.which("agy") is None:
        return None
    path = Path.home() / AGY_SETTINGS
    trusted = _load(path)[0].get("trustedWorkspaces")
    here = cwd.resolve()
    if isinstance(trusted, list) and any(
        isinstance(t, str) and Path(t).resolve() == here for t in trusted
    ):
        detail = f"{here} is in trustedWorkspaces of ~/{AGY_SETTINGS.as_posix()}"
        return _pass("antigravity.trust", "antigravity", detail)
    # Only the agy CLI's list is read: nothing records where the Antigravity
    # IDE keeps trust, so a folder trusted there is not seen and this warns.
    detail = (
        f"{here} is not in trustedWorkspaces of ~/{AGY_SETTINGS.as_posix()}, so "
        "the agy CLI does not load .agents/ (doctor reads only the agy CLI's "
        "list and does not check trust given in the Antigravity IDE)"
    )
    return _warn("antigravity.trust", "antigravity", detail, TRUST_FIX)


def _antigravity_fetch() -> Check:
    """Whether okf's MCP script, which the plugin runs with ``uv run``, can be fetched."""
    import httpx  # only --online needs it

    url = okf_mcp_url()
    again = "check the network and proxy settings, then run kmctl doctor --online again"
    try:
        with httpx.Client(timeout=TIMEOUT, follow_redirects=True) as client:
            response = client.head(url)
    except httpx.HTTPError as error:
        detail = f"could not fetch {url} ({error})"
        return _fail("antigravity.okf-mcp-url", "antigravity", detail, again)
    if response.status_code != 200:
        detail = f"{url} answered HTTP {response.status_code}"
        return _fail("antigravity.okf-mcp-url", "antigravity", detail, again)
    return _pass("antigravity.okf-mcp-url", "antigravity", f"{url} can be fetched")


# OpenCode ----------------------------------------------------------------------


def _listed(cid: str, problems: list[str], fix: str, passed: str) -> Check:
    """A check that fails naming up to ``SHOWN_PROBLEMS`` of ``problems``, or passes."""
    if not problems:
        return _pass(cid, "opencode", passed)
    shown = problems[:SHOWN_PROBLEMS]
    if len(problems) > SHOWN_PROBLEMS:
        shown.append(f"and {len(problems) - SHOWN_PROBLEMS} more")
    return _fail(cid, "opencode", ", ".join(shown), fix)


def _opencode_agents(cwd: Path) -> Check:
    """Whether the agents in .opencode/agents/ are kmctl's translation, not APM's Claude-format copies."""
    try:
        problems = opencode.agent_problems(cwd)
    except PluginError as error:
        detail, _, fix = str(error).rpartition("; ")
        return _fail("opencode.agents", "opencode", detail or fix, fix)
    passed = f"{opencode.AGENTS.as_posix()}/ holds the agents in OpenCode's format"
    return _listed("opencode.agents", problems, opencode.FIX, passed)


def _opencode_rules(cwd: Path) -> Check:
    """Whether .opencode/rules/ and opencode.json's instructions entry are what this kmctl writes."""
    passed = (
        f"{opencode.RULES.as_posix()}/ holds kmctl's rules and "
        f"{opencode.CONFIG.as_posix()} lists them"
    )
    return _listed("opencode.rules", opencode.rule_problems(cwd), opencode.FIX, passed)


def _opencode_mcp(cwd: Path) -> Check:
    """Whether opencode.json declares okf's MCP server as APM writes it from kmctl's package."""
    shown = opencode.CONFIG.as_posix()
    if opencode.mcp_present(cwd):
        detail = f"{shown} declares okf's MCP server {MCP_NAME}"
        return _pass("opencode.okf-mcp", "opencode", detail)
    detail = (
        f"{shown} is missing okf's MCP server {MCP_NAME} as kmctl's package declares it"
    )
    return _fail("opencode.okf-mcp", "opencode", detail, opencode.APM_FIX)


def _opencode_hook(cwd: Path) -> Check:
    """Whether the briefing plugin is the one this kmctl writes."""
    passed = f"{opencode.PLUGIN.as_posix()} is the briefing plugin this kmctl writes"
    return _listed("opencode.hook", opencode.hook_problems(cwd), opencode.FIX, passed)


# One harness, and all of it ------------------------------------------------------


def _harness(cwd: Path, scope: Scope, harness: str, online: bool) -> list[Check]:
    """Every check of one harness installed at ``scope``."""
    lock_check, lock = _lock(cwd, scope, harness)
    # OpenCode's agents are rewritten by patch, so they cannot match the lock.
    rewritten = opencode.agent_paths(cwd) if harness == "opencode" else frozenset()
    checks = [
        lock_check,
        _deployed(
            cwd,
            scope,
            harness,
            f"{harness}.files",
            "kmctl",
            kmctl_files(lock),
            rewritten,
        ),
        _deployed(
            cwd,
            scope,
            harness,
            f"{harness}.okf-skills",
            "okf-skills",
            _okf_package(lock),
            rewritten,
        ),
    ]
    if harness == "claude":
        checks += [
            _claude_hook(cwd, scope),
            _claude_mcp(cwd, scope),
            _claude_kmctl_mcp(cwd, scope),
            _claude_old_plugin(cwd, scope),
        ]
        return checks
    if harness == "opencode":
        return checks + [
            _opencode_agents(cwd),
            _opencode_rules(cwd),
            _opencode_mcp(cwd),
            _opencode_hook(cwd),
        ]
    checks += [
        _antigravity_plugin(cwd),
        _antigravity_hook(cwd),
        _antigravity_apm_hooks(cwd),
        _antigravity_mcp(cwd),
        _antigravity_kmctl_mcp(cwd),
    ]
    trust = _antigravity_trust(cwd)
    if trust is not None:
        checks.append(trust)
    if online:
        checks.append(_antigravity_fetch())
    return checks


def _where(cwd: Path, scope: Scope, found: list[str]) -> list[Check]:
    """Which harnesses are installed, or that none is and how to install one.

    At project scope with no Claude Code install here but one at user scope,
    ``claude.scope`` passes and points at ``kmctl doctor --scope user``
    rather than suggesting a second install.
    """
    checks = []
    if found:
        at = " at user scope" if scope == "user" else ""
        checks.append(
            _pass("kmctl.harness", None, f"installed for {', '.join(found)}{at}")
        )
    if (
        scope == "project"
        and "claude" not in found
        and "claude" in harnesses_found(cwd, "user")
    ):
        detail = "installed at user scope; run kmctl doctor --scope user"
        checks.append(_pass("claude.scope", "claude", detail))
    if not checks:
        where = "at user scope" if scope == "user" else "in this repository"
        checks.append(
            _fail(
                "kmctl.harness",
                None,
                f"no kmctl harness {where}",
                _install_fix("claude", scope),
            )
        )
    return checks


def run_doctor(
    cwd: Path, scope: Scope = "project", online: bool = False
) -> DoctorResult:
    """Run every check for the repository at ``cwd``, or for the user-scope install.

    In order: this kmctl's version (``kmctl.version``); the tools
    (``dep.uv``, ``dep.git``, ``dep.apm``, and ``dep.claude``, ``dep.agy`` or
    ``dep.opencode`` for each harness found, which warn rather than fail
    when missing); at project scope, the ``kmctl init`` files
    (``init.okf``, ``init.docs``); which harnesses are installed
    (``kmctl.harness``, or ``claude.scope`` when only a user-scope install
    exists); then each harness's checks: ``HARNESS.lock``, ``.files``,
    ``.okf-skills``, ``.okf-mcp``, ``.kmctl-mcp`` (claude and antigravity
    only), and for claude ``claude.hook`` and
    ``claude.old-plugin``, for antigravity ``antigravity.plugin``,
    ``antigravity.hook``, ``antigravity.trust`` (when agy is on PATH; it
    warns rather than fails) and,
    with ``online``, ``antigravity.okf-mcp-url``, for opencode
    ``opencode.agents``, ``opencode.rules`` and ``opencode.hook``. ``dep.opencode``
    checks opencode is on PATH when OpenCode is installed.

    Parameters
    ----------
    cwd :
        The repository.
    scope :
        ``project`` checks the install in ``cwd``; ``user`` checks the one in
        ``~/.apm/`` and Claude Code's user folder.
    online :
        Also fetch okf's MCP script URL, the one check that uses the network.

    Returns
    -------
    DoctorResult
        Every check, and whether none failed; a warning fails nothing.
    """
    cwd = cwd.resolve()
    found = harnesses_found(cwd, scope)
    checks = [_pass("kmctl.version", None, f"kmctl {cli_version()}")]
    checks += _dependencies(cwd, found)
    if scope == "project":
        checks += _init(cwd)
    checks += _where(cwd, scope, found)
    for harness in found:
        checks += _harness(cwd, scope, harness, online)
    return DoctorResult(all(c.ok for c in checks), checks)


def as_json(result: DoctorResult) -> str:
    """``result`` as one JSON object: ok, and checks with id, harness, status, ok, detail and fix.

    ``ok`` is true for a warning, so it still means "nothing failed".
    """
    return json.dumps(
        {
            "ok": result.ok,
            "checks": [
                {
                    "id": c.id,
                    "harness": c.harness,
                    "status": c.status,
                    "ok": c.ok,
                    "detail": c.detail,
                    "fix": c.fix,
                }
                for c in result.checks
            ],
        }
    )


def render(result: DoctorResult) -> str:
    """One line per check: ``ok   ID: DETAIL``, ``warn ID: DETAIL; FIX`` or ``fail ID: DETAIL; FIX``."""
    return "\n".join(
        f"ok   {c.id}: {c.detail}"
        if c.status == "ok"
        else f"{c.status} {c.id}: {c.detail}; {c.fix}"
        for c in result.checks
    )
