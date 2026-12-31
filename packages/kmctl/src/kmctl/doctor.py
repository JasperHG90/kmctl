"""Check that kmctl's tools, its installed package and the ``kmctl init`` files are in place.

``run_doctor`` returns one ``Check`` per thing it looked at and prints
nothing, so the CLI, the tests and the CI action can all call it. It reads
files and runs one command, APM's ``--version`` at the pinned release from
uv's cache (``uv tool run --offline``), which opens no connection and writes
nothing (spike:kmctl-doctor/4). Only with
``online`` does it fetch okf's MCP script URL.

It finds the harnesses installed here from what an install leaves, never
from what is missing: the targets in apm.yml, the paths apm.lock.yaml lists
for the kmctl package and its sub-packages, and the kmctl hook in Claude
Code's settings.json or in ``.agents/hooks.json``. Any one marks the
harness, so a deleted piece is reported by name instead of hiding the
harness.
"""

import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from kmctl import antigravity
from kmctl.pin import pinned
from kmctl.plugin import (
    APM_CLI,
    HARNESSES,
    KMCTL_MCP_NAME,
    MCP_NAME,
    OKF_AGENTS,
    OKF_COMMIT,
    OKF_SKILLS,
    PACKAGE_PATHS,
    SWITCH_FIX,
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
    is_okf_server,
    is_script_hook,
    kmctl_files,
    kmctl_hooks,
    kmctl_package,
    kmctl_server_current,
    new_entry,
    okf_files,
    okf_mcp_url,
    okf_skills_locked,
    okf_whole_package,
    other_okf_server,
    package_ref,
    read_json,
    read_lock,
    read_manifest,
    settings_path,
    shown_path,
    user_mcp_file,
    xdg_config_home,
    xdg_data_home,
)

#: The command doctor runs to see that APM runs at the pinned release without the network.
APM_VERSION_ARGS = ("tool", "run", "--offline", "--from", APM_CLI, "apm", "--version")
#: The folder each harness's files go in, relative to the repository.
FOLDERS = {"claude": ".claude", "antigravity": ".agents"}
#: The agy CLI settings file under HOME that lists the trusted folders.
AGY_SETTINGS = Path(".gemini") / "antigravity-cli" / "settings.json"
TRUST_FIX = 'run agy in this folder and choose "Yes, I trust this folder"'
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


def _install_fix(harness: str, scope: Scope) -> str:
    """The commands that put back a missing piece APM installs for ``harness`` (ADR 0021)."""
    g = " -g" if scope == "user" else ""
    return f"run apm install{g} --target {harness} (kmctl's package must be in apm.yml)"


def _update_fix(harness: str, scope: Scope) -> str:
    """The steps that bring ``harness``'s install to this kmctl's version.

    They give the whole entry, because a move across ``LAST_ROOT_RELEASE``
    changes its path as well as its ref (ADR 0045).
    """
    g = " -g" if scope == "user" else ""
    return (
        f"set kmctl's entry in apm.yml to {json.dumps(new_entry())}, run apm install{g} "
        f"--target {harness}"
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


def _kmctl_mark(cwd: Path, scope: Scope, harness: str) -> bool:
    """Whether kmctl's SessionStart hook for ``harness`` is there."""
    if harness == "claude":
        return bool(kmctl_hooks(settings_path(cwd, scope)))
    return antigravity.hook_present(cwd)


def harnesses_found(cwd: Path, scope: Scope = "project") -> list[str]:
    """The harnesses kmctl is installed for at ``scope``, from what an install leaves.

    Antigravity installs per repository only, so at user scope only
    ``claude`` can be found. apm.yml's ``targets`` count only when the lock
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
) -> Check:
    """Whether every file the lock lists for ``package`` for ``harness`` is there unchanged."""
    install = _install_fix(harness, scope)
    folder = FOLDERS[harness]
    if package is None:
        return _fail(cid, harness, f"apm.lock.yaml does not list {what}", install)
    root = apm_root(cwd, scope)
    paths = [p for p in package.deployed_files if harness in harnesses_of_path(p)]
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


def _okf_skills(cwd: Path, scope: Scope, harness: str, lock: Lock | None) -> Check:
    """Whether the lock lists okf's four skill folders and every file of theirs for ``harness`` is there.

    A lock that holds okf-skills as one package is an install APM 0.33.0
    made, which APM 0.39 cannot take over in place.
    """
    cid = f"{harness}.okf-skills"
    if okf_whole_package(lock):
        detail = (
            "apm.lock.yaml holds okf-skills as one package, as APM 0.33.0 installed it"
        )
        return _fail(cid, harness, detail, SWITCH_FIX)
    missing = [n for n in OKF_SKILLS if n not in okf_skills_locked(lock)]
    if missing:
        detail = f"apm.lock.yaml lists no okf skill {', '.join(missing)}"
        return _fail(cid, harness, detail, _install_fix(harness, scope))
    return _deployed(cwd, scope, harness, cid, "okf skill", okf_files(lock))


# Claude Code -------------------------------------------------------------------


def _hook_check(
    cid: str, harness: str, shown: str, commands: list[str], install: str
) -> Check:
    """One kmctl SessionStart hook that runs the shipped script passes; the old inline hook, none or several fail."""
    if any(not is_script_hook(c) for c in commands):
        detail = (
            f"{shown} holds the inline kmctl hook APM 0.33.0 installed, which APM "
            "0.39 cannot replace"
        )
        return _fail(cid, harness, detail, SWITCH_FIX)
    if not commands:
        return _fail(
            cid,
            harness,
            f"the kmctl SessionStart hook is missing from {shown}",
            install,
        )
    if len(commands) > 1:
        detail = f"{shown} holds {len(commands)} kmctl SessionStart hooks"
        return _fail(cid, harness, detail, f"keep one of them in {shown}")
    return _pass(cid, harness, f"{shown} runs kmctl's SessionStart hook script")


def _claude_hook(cwd: Path, scope: Scope) -> Check:
    """Whether settings.json holds exactly one kmctl SessionStart hook, the shipped script."""
    path = settings_path(cwd, scope)
    shown = shown_path(path, cwd)
    _, broken = _load(path)
    if broken:
        return _fail("claude.hook", "claude", f"{shown} {broken}", f"fix {shown}")
    commands = [str(h.get("command", "")) for h in kmctl_hooks(path)]
    return _hook_check(
        "claude.hook", "claude", shown, commands, _install_fix("claude", scope)
    )


def _claude_agents(cwd: Path, scope: Scope, lock: Lock | None) -> Check:
    """Whether the copies of okf's agents kmctl's package ships for Claude Code are listed and there."""
    package = kmctl_files(lock)
    listed = set(package.deployed_files) if package else set()
    root = apm_root(cwd, scope)
    missing = [
        name
        for name in OKF_AGENTS
        if f".claude/agents/{name}.md" not in listed
        or not (root / ".claude" / "agents" / f"{name}.md").is_file()
    ]
    if missing:
        detail = f"okf's agent {', '.join(missing)} is missing for Claude Code"
        return _fail(
            "claude.okf-agents", "claude", detail, _install_fix("claude", scope)
        )
    return _pass(
        "claude.okf-agents", "claude", f"okf's agents {', '.join(OKF_AGENTS)} are there"
    )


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


# Antigravity -------------------------------------------------------------------


def _antigravity_hook(cwd: Path) -> Check:
    """Whether APM's .agents/hooks.json holds exactly one kmctl SessionStart hook, the shipped script."""
    shown = antigravity.APM_HOOKS.as_posix()
    _, broken = _load(cwd / antigravity.APM_HOOKS)
    if broken:
        return _fail(
            "antigravity.hook",
            "antigravity",
            f"{shown} {broken}",
            f"repair {shown} by hand",
        )
    commands = antigravity.kmctl_start_commands(cwd)
    return _hook_check(
        "antigravity.hook", "antigravity", shown, commands, antigravity.APM_FIX
    )


def _antigravity_okf_stop(cwd: Path) -> Check:
    """Whether APM's hooks.json no longer runs okf's Stop check as APM 0.33.0 wrote it, which fails in agy."""
    shown = antigravity.APM_HOOKS.as_posix()
    cid = "antigravity.okf-stop"
    try:
        present = antigravity.apm_okf_stop_present(cwd)
    except PluginError:
        detail = f"{shown} is not a JSON object, so agy cannot load its hooks"
        return _fail(cid, "antigravity", detail, f"repair {shown} by hand")
    if present:
        detail = (
            f"{shown} holds the okf Stop handler APM 0.33.0 wrote, which fails at "
            "the end of every turn in Antigravity"
        )
        return _fail(cid, "antigravity", detail, SWITCH_FIX)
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


# One harness, and all of it ------------------------------------------------------


def _harness(cwd: Path, scope: Scope, harness: str, online: bool) -> list[Check]:
    """Every check of one harness installed at ``scope``."""
    lock_check, lock = _lock(cwd, scope, harness)
    checks = [
        lock_check,
        _deployed(
            cwd,
            scope,
            harness,
            f"{harness}.files",
            "kmctl",
            kmctl_files(lock),
        ),
        _okf_skills(cwd, scope, harness, lock),
    ]
    if harness == "claude":
        checks += [
            _claude_hook(cwd, scope),
            _claude_agents(cwd, scope, lock),
            _claude_mcp(cwd, scope),
            _claude_kmctl_mcp(cwd, scope),
        ]
        return checks
    checks += [
        _antigravity_hook(cwd),
        _antigravity_okf_stop(cwd),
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
    rather than suggesting a second install. An opencode install alone counts
    as a harness; ``opencode.install`` says whether it works.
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
    if not checks and _opencode_installed(cwd):
        checks.append(_pass("kmctl.harness", None, "installed for opencode"))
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


# The opencode install ----------------------------------------------------------------


#: The opencode release whose plugin API ``opencode/kmctl.js`` needs.
OPENCODE_MIN = "2.0.24"
#: The fix for every opencode failure: re-stage from a kmctl checkout.
OPENCODE_FIX = "run scripts/install_opencode.py from a kmctl checkout"


def _opencode_payload() -> Path:
    """Where ``scripts/install_opencode.py`` stages the payload (resolved the same way it does)."""
    return xdg_data_home() / "kmctl" / "opencode"


def _opencode_links(cwd: Path) -> list[Path]:
    """Every link to a staged shim, in the user and project plugin folders.

    Any symlink to a ``kmctl.js`` counts, so an install made with ``--dest``
    is found too. A dangling link counts: the payload may be gone while the
    link stays, which is a broken install, not an absent one.
    """
    found = []
    for folder in (
        xdg_config_home() / "opencode" / "plugins",
        cwd / ".opencode" / "plugins",
    ):
        if not folder.is_dir():
            continue
        for path in sorted(folder.iterdir()):
            if path.is_symlink() and path.resolve().name == "kmctl.js":
                found.append(path)
    return found


def _opencode_installed(cwd: Path) -> bool:
    """Whether ``scripts/install_opencode.py`` left an install opencode loads here, broken or not."""
    return _opencode_payload().exists() or bool(_opencode_links(cwd))


def _opencode_version() -> str | None:
    """The version ``opencode --version`` prints, or None when it cannot be read."""
    if shutil.which("opencode") is None:
        return None
    try:
        proc = subprocess.run(
            ["opencode", "--version"],
            capture_output=True,
            text=True,
            check=False,
            timeout=TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    match = re.search(r"\bv?(\d+\.\d+\.\d+)", proc.stdout)
    return match.group(1) if match else None


def _opencode_payload_problem(payload: Path, shared: bool) -> Check | None:
    """What is wrong with the payload staged at ``payload``, or None when it is whole and fresh.

    A ``shared`` payload serves every project, so the kmctl on PATH decides
    whether it is fresh. A project's pinned copy (``KMCTL_PINNED``) may be
    another release, so there a difference only warns. A payload linked only
    from this project is this project's kmctl's to judge, pinned or not.
    """
    fix = OPENCODE_FIX
    if payload != _opencode_payload().resolve():
        fix = f"run scripts/install_opencode.py --dest {payload.parent} from a kmctl checkout"
    if not (payload / "kmctl.js").is_file():
        detail = f"missing payload: there is no {payload / 'kmctl.js'}"
        return _fail("opencode.install", None, detail, fix)
    try:
        wiring = json.loads((payload / "wiring.json").read_text())
        staged = (wiring.get("kmctl_version"), wiring.get("okf_commit"))
    except (OSError, ValueError, AttributeError):
        detail = f"{payload / 'wiring.json'} is missing or does not parse"
        return _fail("opencode.install", None, detail, fix)
    if staged == (cli_version(), OKF_COMMIT):
        return None
    detail = (
        f"the payload at {payload} was staged by kmctl {staged[0]} with okf commit "
        f"{staged[1]}; this kmctl is {cli_version()} with {OKF_COMMIT}"
    )
    if shared and pinned():
        return _warn(
            "opencode.install",
            None,
            f"{detail}, the release this project pins, so doctor cannot tell "
            "whether the payload is stale",
            "run kmctl doctor in a folder that pins no kmctl, which checks it "
            "against the kmctl on PATH",
        )
    return _fail(
        "opencode.install",
        None,
        f"the staged payload is stale: {detail}",
        f"{fix} at tag {package_ref()}",
    )


def _opencode(cwd: Path) -> list[Check]:
    """One check on the opencode install: present, fresh, singly linked, supported (ADR 0090).

    It reads the files ``scripts/install_opencode.py`` writes: the plugin
    links, and the ``wiring.json`` of each payload they point at (its
    ``kmctl_version`` and ``okf_commit`` against this kmctl's). Absent is a
    pass: opencode is not an APM target, so the install exists only where
    someone ran the installer. A failure is reported before a warning.
    """
    if not _opencode_installed(cwd):
        return [_pass("opencode.install", None, "opencode is not installed")]
    links = _opencode_links(cwd)
    payloads = {link.resolve().parent for link in links} or {
        _opencode_payload().resolve()
    }
    project = cwd / ".opencode" / "plugins"
    shared = {link.resolve().parent for link in links if link.parent != project}
    shared.add(_opencode_payload().resolve())
    problems = [
        problem
        for payload in sorted(payloads)
        if (problem := _opencode_payload_problem(payload, payload in shared))
        is not None
    ]
    failed = [problem for problem in problems if not problem.ok]
    if failed:
        return failed[:1]
    if len(links) > 1:
        return [
            _fail(
                "opencode.install",
                None,
                f"the plugin is linked {len(links)} times ({', '.join(str(p) for p in links)}); "
                "project and user scope together load it twice",
                "remove one of the links and re-run kmctl doctor",
            )
        ]
    if not links:
        return [
            _fail(
                "opencode.install",
                None,
                f"the payload at {_opencode_payload()} has no plugin link",
                OPENCODE_FIX,
            )
        ]
    version = _opencode_version()
    if version is not None and tuple(int(part) for part in version.split(".")) < tuple(
        int(part) for part in OPENCODE_MIN.split(".")
    ):
        return [
            _fail(
                "opencode.install",
                None,
                f"opencode {version} is older than {OPENCODE_MIN}; the plugin API needs {OPENCODE_MIN}",
                "upgrade opencode (https://opencode.ai/docs)",
            )
        ]
    if problems:
        return problems
    if version is None:
        return [
            _warn(
                "opencode.install",
                None,
                "the install is present, but opencode is not on PATH or its version cannot be read",
                "install opencode (https://opencode.ai/docs), or put it on PATH",
            )
        ]
    return [
        _pass(
            "opencode.install",
            None,
            f"the opencode install is present at {payloads.pop()}, linked once, opencode {version}",
        )
    ]


def run_doctor(
    cwd: Path, scope: Scope = "project", online: bool = False
) -> DoctorResult:
    """Run every check for the repository at ``cwd``, or for the user-scope install.

    In order: this kmctl's version (``kmctl.version``); the tools
    (``dep.uv``, ``dep.git``, ``dep.apm``, and ``dep.claude`` or
    ``dep.agy`` for each harness found, which warn rather than fail when
    missing); at project scope, the ``kmctl init`` files (``init.okf``,
    ``init.docs``); which harnesses are installed (``kmctl.harness``, or
    ``claude.scope`` when only a user-scope install exists); then each
    harness's checks: ``HARNESS.lock``, ``.files``, ``.okf-skills`` (okf's
    four skill folders), ``.okf-mcp`` and ``.kmctl-mcp``, and for claude
    ``claude.hook`` and ``claude.okf-agents``, for antigravity
    ``antigravity.hook``, ``antigravity.okf-stop`` (the okf Stop handler APM
    0.33.0 wrote, which the one-time switch takes out), ``antigravity.trust``
    (when agy is on PATH; it warns rather than fails) and, with ``online``,
    ``antigravity.okf-mcp-url``. Finally the opencode install
    (``opencode.install``), which reads what ``scripts/install_opencode.py``
    stages and passes when opencode is not installed.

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
    checks += _opencode(cwd)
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
