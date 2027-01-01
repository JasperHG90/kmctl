"""The pieces of an APM install of kmctl's package that doctor, the briefing and the CLI share (ADR 0014, ADR 0020).

APM installs kmctl's package from a repository's apm.yml: the skills,
okf's agents, the rules, the SessionStart hooks, okf's four
skill folders and the MCP servers. kmctl writes nothing of its own into an
install (ADR 0079).

Each function prints nothing, so ``kmctl doctor`` and the Antigravity module
can reuse the hook entry, the MCP entries and the lock readers.
"""

import json
import os
import re
from collections.abc import Sequence
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field, ValidationError

Scope = Literal["project", "user"]
#: The harnesses kmctl's package installs for, in the order doctor lists them.
HARNESSES = ("claude", "antigravity")
#: The APM release kmctl's docs and doctor name, run through uvx.
APM_CLI = "apm-cli==0.39.3"
#: kmctl's GitHub repository.
REPO = "JasperHG90/kmctl"
#: Where kmctl's package comes from: the git URL of the apm.yml entry it suggests.
DEFAULT_SOURCE = f"https://github.com/{REPO}.git"
#: The package's folder inside the source repository, for releases after
#: LAST_ROOT_RELEASE (ADR 0045).
PACKAGE_PATH = "packages/kmctl/apm"
#: The package's folder in releases up to LAST_ROOT_RELEASE.
ROOT_PACKAGE_PATH = "apm"
#: Every folder kmctl's package has had, so an entry or lock pinned to either is kmctl's.
PACKAGE_PATHS = (PACKAGE_PATH, ROOT_PACKAGE_PATH)
#: The okf-skills commit packages/kmctl/apm/apm.yml pins; a test keeps the two equal.
OKF_COMMIT = "a8b96420de90d102c43cda1693d01ec4f925f2ab"
#: okf-skills' repository, as apm.yml names it and apm.lock.yaml records it.
OKF_REPO = "scaccogatto/okf-skills"
#: okf's skill folders, which kmctl's package depends on one by one at
#: OKF_COMMIT. APM 0.39 parks the whole okf-skills repository as a Claude Code
#: plugin, so kmctl names each folder instead (ADR 0079).
OKF_SKILLS = ("okf", "validate", "backfill", "visualize")
#: okf's agents, which kmctl's package ships as copies of okf's files at
#: OKF_COMMIT, for Claude Code only: APM takes no single agent file from okf.
OKF_AGENTS = ("bundle-weaver", "event-analyzer")
#: The name kmctl gives okf's MCP server. It is okf's own name for it, so one
#: direct server holds it and apm audit finds that server in the lock (issue #28).
MCP_NAME = "bundle"
#: What marks an MCP server as okf's, under whatever name it was added.
OKF_MCP_SCRIPT = "okf_mcp.py"
#: The script kmctl's SessionStart hook runs, in each harness's sub-package.
HOOK_SCRIPT = "kmctl-briefing.sh"
#: What marks the inline hook APM 0.33.0 installed from kmctl up to v1.0.0,
#: which APM 0.39 refuses; doctor names it so it can be switched.
INLINE_HOOK_MARK = "kmctl briefing"
#: The upgrade guide that switches an install made with APM 0.33.0.
SWITCH_PAGE = "docs/how-to/upgrade-from-v0-18-to-v1-0.md"
#: The fix for a piece only APM 0.33.0 wrote.
SWITCH_FIX = (
    "switch the install to APM 0.39.3 once, as "
    f"https://github.com/JasperHG90/kmctl/blob/main/{SWITCH_PAGE} says"
)
#: The last release built from the repository root; later ones build from
#: packages/kmctl (ADR 0044). scripts/release.py keeps the same cutoff.
LAST_ROOT_RELEASE = "v0.12.2"
#: The folder releases after LAST_ROOT_RELEASE build kmctl from.
SUBDIRECTORY = "packages/kmctl"
_TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?$")
_PRE = {"a": 0, "b": 1, "rc": 2}


def tag_version(tag: str) -> tuple[int, ...] | None:
    """``tag`` (vX.Y.Z, or with an a, b or rc suffix) as a sortable tuple, or None."""
    match = _TAG.match(tag)
    if match is None:
        return None
    major, minor, patch, pre, n = match.groups()
    tail = (_PRE[pre], int(n)) if pre else (3, 0)
    return (int(major), int(minor), int(patch), *tail)


def is_root_release(ref: str) -> bool:
    """Whether ``ref`` is a release tag at or before ``LAST_ROOT_RELEASE``.

    Those tags built kmctl from the repository root and kept its APM package
    in ``apm/``. A later tag, or a ref that is not a release tag, such as a
    branch or a dev build, points at a commit after both moves.
    """
    tag, last = tag_version(ref), tag_version(LAST_ROOT_RELEASE)
    return tag is not None and last is not None and tag <= last


def subdirectory_fragment(ref: str) -> str:
    """``#subdirectory=packages/kmctl`` when ``ref`` builds from there, else empty (``is_root_release``)."""
    return "" if is_root_release(ref) else f"#subdirectory={SUBDIRECTORY}"


def package_path(ref: str) -> str:
    """The folder of kmctl's APM package at ``ref``: ``apm`` up to ``LAST_ROOT_RELEASE``, else ``PACKAGE_PATH``."""
    return ROOT_PACKAGE_PATH if is_root_release(ref) else PACKAGE_PATH


def hook_install(cli_version: str) -> str:
    """The source the hook's hints install for kmctl at ``cli_version`` (ADR 0044)."""
    ref = f"v{cli_version}"
    return f"git+https://github.com/{REPO}@{ref}{subdirectory_fragment(ref)}"


#: What the hook scripts' hints install: this CLI's own release, as the scripts name it.
HOOK_INSTALL = hook_install(version("kmctl"))
#: The command each harness's hooks.json in the package runs. APM rewrites
#: the placeholder to where it deploys the script for each harness and scope.
HOOK_COMMAND = f'sh "${{CLAUDE_PLUGIN_ROOT}}/{HOOK_SCRIPT}"'
HOOK_DESCRIPTION = (
    "kmctl: print the knowledge briefing (where knowledge lives, the skills, "
    "one reading rule). Never blocks."
)
HOOK_TIMEOUT = 10


class PluginError(Exception):
    """An install step that failed; the message names the fix."""


class LockDependency(BaseModel):
    """One package in apm.lock.yaml, with the fields kmctl reads."""

    repo_url: str | None = Field(
        default=None, description="Where the package came from, such as owner/repo."
    )
    host: str | None = Field(
        default=None, description="The git host, when it is not github.com."
    )
    port: int | None = Field(default=None, description="The git host's port, if any.")
    name: str | None = Field(default=None, description="The package's apm.yml name.")
    virtual_path: str | None = Field(
        default=None, description="The package's folder inside its repository."
    )
    resolved_ref: str | None = Field(
        default=None, description="The ref APM installed, such as v0.4.0."
    )
    resolved_commit: str | None = Field(
        default=None, description="The commit that ref resolved to."
    )
    deployed_files: list[str] = Field(
        default_factory=list, description="Files and folders APM wrote for it."
    )
    deployed_file_hashes: dict[str, str] = Field(
        default_factory=dict,
        description="Each deployed file's hash as APM recorded it, sha256:HEX.",
    )


class Lock(BaseModel):
    """apm.lock.yaml, with the fields kmctl reads."""

    dependencies: list[LockDependency] = Field(
        default_factory=list, description="The installed packages."
    )


def cli_version() -> str:
    """This kmctl's version, which names the package tag it installs."""
    return version("kmctl")


def package_ref() -> str:
    """The git tag of the package this CLI installs: ``v<cli version>`` (ADR 0001)."""
    return f"v{cli_version()}"


def okf_mcp_url() -> str:
    """The raw URL of okf's MCP server script at the pinned okf-skills commit."""
    return (
        f"https://raw.githubusercontent.com/scaccogatto/okf-skills/{OKF_COMMIT}"
        "/servers/okf_mcp.py"
    )


def skills_dir() -> Path:
    """The package's skills/ folder: package data in a wheel, the repository in a checkout."""
    package = Path(str(files("kmctl")))
    if (package / "_skills").is_dir():
        return package / "_skills"
    return Path(__file__).resolve().parents[2] / "apm" / ".apm" / "skills"


def claude_config_dir() -> Path:
    """The folder Claude Code reads user files from: $CLAUDE_CONFIG_DIR, by default ~/.claude."""
    configured = os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(configured) if configured else Path.home() / ".claude"


def xdg_data_home() -> Path:
    """$XDG_DATA_HOME, by default ~/.local/share."""
    configured = os.environ.get("XDG_DATA_HOME")
    return Path(configured) if configured else Path.home() / ".local" / "share"


def xdg_config_home() -> Path:
    """$XDG_CONFIG_HOME, by default ~/.config."""
    configured = os.environ.get("XDG_CONFIG_HOME")
    return Path(configured) if configured else Path.home() / ".config"


def settings_path(cwd: Path, scope: Scope) -> Path:
    """The settings.json the hook goes in: the repository's, or the user's."""
    if scope == "user":
        return claude_config_dir() / "settings.json"
    return cwd / ".claude" / "settings.json"


def apm_dir(cwd: Path, scope: Scope) -> Path:
    """The folder holding apm.yml and apm.lock.yaml: the repository, or ~/.apm at user scope."""
    return Path.home() / ".apm" if scope == "user" else cwd


def apm_root(cwd: Path, scope: Scope) -> Path:
    """Where APM runs, which is also the root of the paths its lock records."""
    return Path.home() if scope == "user" else cwd


def user_mcp_file() -> Path:
    """The file claude keeps user-scope MCP servers in."""
    configured = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(configured) if configured else Path.home()) / ".claude.json"


# apm.yml and the APM install ---------------------------------------------------


def read_manifest(path: Path) -> Any:
    """The apm.yml at ``path``, parsed, or None when there is none or it is empty.

    Raises
    ------
    PluginError
        When the file is not UTF-8 text or not a YAML mapping.
    """
    if not path.is_file():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as error:
        raise PluginError(
            f"{path} is not valid UTF-8 YAML ({error}); fix it, then run the command again"
        ) from error
    if data is not None and not isinstance(data, dict):
        raise PluginError(
            f"{path} is not a YAML mapping; fix it, then run the command again"
        )
    return data


def apm_entries(data: Any) -> list[object]:
    """The ``dependencies.apm`` list of a parsed apm.yml, or an empty list."""
    deps = data.get("dependencies") if isinstance(data, dict) else None
    entries = deps.get("apm") if isinstance(deps, dict) else None
    return list(entries) if isinstance(entries, list) else []


def read_lock(cwd: Path, scope: Scope) -> Lock | None:
    """The apm.lock.yaml APM keeps for ``scope``, or None when there is none or it does not parse."""
    path = apm_dir(cwd, scope) / "apm.lock.yaml"
    if not path.is_file():
        return None
    try:
        return Lock.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    except (yaml.YAMLError, UnicodeDecodeError, ValidationError):
        return None


def kmctl_package(lock: Lock | None) -> LockDependency | None:
    """The kmctl package's entry in the lock, or None."""
    for dep in lock.dependencies if lock else []:
        if dep.name == "kmctl" and dep.virtual_path in PACKAGE_PATHS:
            return dep
    return None


def kmctl_files(lock: Lock | None) -> LockDependency | None:
    """kmctl's package with its sub-packages' deployed files folded in, or None.

    APM records the package's ``claude`` and ``antigravity`` folders (under
    ``packages/kmctl/apm/`` or, for an older release, ``apm/``) as entries of their
    own (named ``kmctl-claude`` and ``kmctl-antigravity``, from the same
    repository), and the rules and hooks are listed there, not under
    ``kmctl`` (ADR 0020).
    """
    package = kmctl_package(lock)
    if package is None or lock is None:
        return package
    files = list(package.deployed_files)
    hashes = dict(package.deployed_file_hashes)
    for dep in lock.dependencies:
        sub = (dep.virtual_path or "").startswith(f"{package.virtual_path}/")
        if sub and dep.repo_url == package.repo_url:
            files += [f for f in dep.deployed_files if f not in files]
            hashes.update(dep.deployed_file_hashes)
    return package.model_copy(
        update={"deployed_files": files, "deployed_file_hashes": hashes}
    )


def okf_files(lock: Lock | None) -> LockDependency | None:
    """okf's skill folders in the lock folded into one entry, or None when there is none.

    APM records each folder dependency as an entry of its own, from the same
    repository, with its folder as ``virtual_path``.
    """
    deps = [d for d in lock.dependencies if d.repo_url == OKF_REPO] if lock else []
    if not deps:
        return None
    files = [f for d in deps for f in d.deployed_files]
    hashes = {k: v for d in deps for k, v in d.deployed_file_hashes.items()}
    return deps[0].model_copy(
        update={"deployed_files": files, "deployed_file_hashes": hashes}
    )


def okf_whole_package(lock: Lock | None) -> bool:
    """Whether the lock holds okf-skills as one package, as APM 0.33.0 installed it from kmctl up to v1.0.0."""
    return any(
        d.repo_url == OKF_REPO and not d.virtual_path
        for d in (lock.dependencies if lock else [])
    )


def okf_skills_locked(lock: Lock | None) -> list[str]:
    """The okf skills of OKF_SKILLS that the lock lists as folder dependencies."""
    folders = {
        d.virtual_path
        for d in (lock.dependencies if lock else [])
        if d.repo_url == OKF_REPO
    }
    return [name for name in OKF_SKILLS if f"skills/{name}" in folders]


def _skill_roots(cwd: Path, harness: str) -> list[Path]:
    """The folders APM installs ``harness``'s skills into, from ``cwd``: Claude Code's include the user ones."""
    if harness == "claude":
        return [cwd / ".claude", claude_config_dir(), Path.home() / ".claude"]
    return [cwd / ".agents"]


def _holds_a_kmctl_skill(roots: list[Path]) -> bool:
    """Whether any of ``roots`` holds one of the skills kmctl's package ships."""
    own = (
        [p.name for p in skills_dir().iterdir() if p.is_dir()]
        if skills_dir().is_dir()
        else []
    )
    return any((r / "skills" / n / "SKILL.md").is_file() for r in roots for n in own)


def package_installed(cwd: Path) -> bool:
    """Whether kmctl's package is installed for this repository, for either harness or at user scope.

    Parameters
    ----------
    cwd : Path
        The repository.

    Returns
    -------
    bool
        True when one of kmctl's skills is in the repository's ``.claude/``
        or ``.agents/``, or in the user's Claude Code folder.
    """
    return any(_holds_a_kmctl_skill(_skill_roots(cwd, h)) for h in HARNESSES)


def okf_missing(cwd: Path, harness: str) -> list[str]:
    """okf's skills, and for Claude Code its agents, that are missing where kmctl's own skills are installed.

    It looks in the repository's harness folder and, for Claude Code, in the
    user folders too, so okf installed at the other scope counts. When none
    of those folders holds a kmctl skill, nothing here was installed by APM
    from kmctl's package, and nothing is reported missing.

    Parameters
    ----------
    cwd : Path
        The repository.
    harness : str
        ``claude`` or ``antigravity``.

    Returns
    -------
    list[str]
        Each missing piece as ``skill NAME`` or ``agent NAME``, in OKF_SKILLS
        then OKF_AGENTS order.
    """
    roots = _skill_roots(cwd, harness)
    if not _holds_a_kmctl_skill(roots):
        return []
    missing = [
        f"skill {n}"
        for n in OKF_SKILLS
        if not any((r / "skills" / n / "SKILL.md").is_file() for r in roots)
    ]
    if harness == "claude":
        missing += [
            f"agent {n}"
            for n in OKF_AGENTS
            if not any((r / "agents" / f"{n}.md").is_file() for r in roots)
        ]
    return missing


# The hook ----------------------------------------------------------------------


def hook_entry() -> dict[str, object]:
    """The SessionStart hook kmctl's Claude Code sub-package ships: run the briefing script, never block (I1)."""
    return {
        "type": "command",
        "description": HOOK_DESCRIPTION,
        "command": HOOK_COMMAND,
        "timeout": HOOK_TIMEOUT,
    }


def read_json(path: Path) -> dict[str, Any]:
    """The JSON object in ``path``, or an empty one when the file is missing.

    Raises
    ------
    PluginError
        When the file is not a JSON object.
    """
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8") or "{}")
    except ValueError as error:
        raise PluginError(
            f"{path} is not valid JSON ({error}); fix it, then run the command again"
        ) from error
    if not isinstance(data, dict):
        raise PluginError(
            f"{path} is not a JSON object; fix it, then run the command again"
        )
    return data


def is_script_hook(command: str) -> bool:
    """Whether a hook ``command`` runs kmctl's shipped script, as APM 0.39 deploys it."""
    return HOOK_SCRIPT in command


def is_inline_hook(command: str) -> bool:
    """Whether a hook ``command`` is the inline hook APM 0.33.0 installed from kmctl up to v1.0.0."""
    return INLINE_HOOK_MARK in command and not is_script_hook(command)


def _is_kmctl_hook(hook: object) -> bool:
    """Whether a settings.json hook is kmctl's: the shipped script or the old inline form."""
    if not isinstance(hook, dict):
        return False
    command = str(hook.get("command", ""))
    return is_script_hook(command) or is_inline_hook(command)


def kmctl_hooks(path: Path) -> list[dict[str, Any]]:
    """Every SessionStart hook in the settings.json at ``path`` that is kmctl's, in either form."""
    try:
        data = read_json(path)
    except PluginError:
        return []
    hooks = data.get("hooks")
    groups = hooks.get("SessionStart") if isinstance(hooks, dict) else None
    return [
        hook
        for group in (groups if isinstance(groups, list) else [])
        if isinstance(group, dict) and isinstance(group.get("hooks"), list)
        for hook in group["hooks"]
        if _is_kmctl_hook(hook)
    ]


# okf's MCP server --------------------------------------------------------------


def okf_mcp_launcher(starts: Sequence[str] = ('"$PWD"',)) -> str:
    """A POSIX sh script that starts okf's MCP server on the nearest ``.okf/`` folder.

    It walks up from each start folder in turn to the first folder holding
    ``.okf/`` and runs ``uv run <okf_mcp_url()> <that folder>/.okf``. When no
    start leads to one, it passes ``.okf``, so the server starts and its tools
    report that there is no bundle instead of the server failing to start.

    Parameters
    ----------
    starts :
        Shell words naming the folders to start from, tried in order; one
        that is empty or not a folder is skipped. The default is the working
        folder. The Antigravity plugin passes its own folder first.
    """
    url = okf_mcp_url()
    return (
        f"for d in {' '.join(starts)}; do "
        '[ -n "$d" ] || continue; '
        'd=$(cd "$d" 2>/dev/null && pwd -P) || continue; '
        "while :; do "
        f'if [ -d "$d/.okf" ]; then exec uv run {url} "$d/.okf"; fi; '
        '[ "$d" = / ] && break; d=$(dirname "$d"); '
        "done; done; "
        f"exec uv run {url} .okf"
    )


def okf_mcp_server() -> dict[str, object]:
    """The MCP server entry kmctl writes for okf: the launcher, run by ``sh -c``."""
    return {"type": "stdio", "command": "sh", "args": ["-c", okf_mcp_launcher()]}


# kmctl's own MCP server ----------------------------------------------------------

#: The name kmctl's package gives its own MCP server, ``kmctl mcp``.
KMCTL_MCP_NAME = "kmctl"
#: Where uvx builds ``kmctl mcp`` from, before the release tag.
KMCTL_MCP_SOURCE = "git+https://github.com/JasperHG90/kmctl"


def kmctl_mcp_server(ref: str | None = None) -> dict[str, object]:
    """The MCP server entry kmctl's package declares for ``kmctl mcp``: uvx at release ``ref``.

    ``ref`` is the release tag, by default this kmctl's (``package_ref``), so
    the server runs the release the lock pins (ADR 0026). The package's
    apm.yml declares the same command and args, which a test keeps equal.
    """
    tag = ref or package_ref()
    return {
        "command": "uvx",
        "args": [
            "--from",
            f"{KMCTL_MCP_SOURCE}@{tag}{subdirectory_fragment(tag)}",
            "kmctl",
            "mcp",
        ],
    }


def kmctl_server_current(server: object) -> bool:
    """Whether a ``kmctl`` entry runs the command and args kmctl's package declares at this release.

    Only those two count: APM adds keys such as ``type`` of its own.
    """
    want = kmctl_mcp_server()
    return isinstance(server, dict) and (server.get("command"), server.get("args")) == (
        want["command"],
        want["args"],
    )


def is_okf_server(server: object) -> bool:
    """Whether an MCP server entry runs okf's server script."""
    if not isinstance(server, dict):
        return False
    args = server.get("args")
    words = [str(server.get("command", ""))]
    words += [str(a) for a in args] if isinstance(args, list) else []
    return any(OKF_MCP_SCRIPT in w for w in words)


def other_okf_server(servers: object) -> str | None:
    """The name of an okf MCP server in ``servers`` that is not kmctl's own, or None."""
    if not isinstance(servers, dict):
        return None
    for name, server in servers.items():
        if name != MCP_NAME and is_okf_server(server):
            return str(name)
    return None


def okf_server_current(server: object) -> bool:
    """Whether a ``bundle`` entry runs the command and args kmctl's package declares.

    Only those two count: APM adds keys such as ``type`` of its own.
    """
    want = okf_mcp_server()
    return isinstance(server, dict) and (server.get("command"), server.get("args")) == (
        want["command"],
        want["args"],
    )


def shown_path(path: Path, cwd: Path) -> str:
    """``path`` as a reader finds it: relative to ``cwd`` when inside it, else in full."""
    try:
        return str(path.relative_to(cwd))
    except ValueError:
        return str(path)


def new_entry() -> dict[str, str]:
    """The apm.yml entry for this CLI's package: ``{git, path, ref: v<cli version>}``.

    The path is the package's folder at that ref (``package_path``).
    """
    ref = package_ref()
    return {"git": DEFAULT_SOURCE, "path": package_path(ref), "ref": ref}


def harnesses_of_path(path: str) -> tuple[str, ...]:
    """The harnesses a path apm.lock.yaml lists belongs to: ``.claude/`` is Claude Code's, ``.agents/`` Antigravity's."""
    top = path.split("/", 1)[0]
    if top == ".claude":
        return ("claude",)
    if top == ".agents":
        return ("antigravity",)
    return ()


def harnesses_marked(paths: Sequence[str]) -> set[str]:
    """The harnesses that ``paths`` show are installed."""
    return {h for p in paths for h in harnesses_of_path(p)}
