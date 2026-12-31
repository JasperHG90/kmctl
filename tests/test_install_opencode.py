"""The opencode installer, ``scripts/install_opencode.py`` (eval rows r8-r12, r18).

The installer stages kmctl's payload into a machine-local data folder and links
the shim into the user's opencode plugins folder: kmctl's two skills copied,
okf's four downloaded at the pinned okf-skills commit, each skill's supporting
files staged beside its ``SKILL.md``, both agents converted, and a
``wiring.json`` the shim reads - every skill named with its body as ``content``,
which opencode requires. One symlink, never both project and user links, which
would load the plugin twice. ``--dest DIR`` installs the payload and the link
into DIR instead. ``--uninstall`` removes exactly what install created. The okf
download and the tree listing are faked here: no test touches the network.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from kmctl.plugin import OKF_COMMIT, cli_version
from scripts import install_opencode as installer

ROOT = Path(__file__).resolve().parent.parent
SHIM = ROOT / "opencode" / "kmctl.js"
KMCTL_SKILLS = ("decision-gaps", "write-docs")
OKF_SKILLS = ("okf", "validate", "backfill", "visualize")
AGENTS = ("bundle-weaver", "event-analyzer")
#: okf-skills' support files at the pin, as the fake tree API lists them:
#: OKF_COMMIT's real skills/ folder - scripts, references and templates.
OKF_SUPPORT = (
    "skills/backfill/scripts/okf_backfill_events.py",
    "skills/okf/agents/openai.yaml",
    "skills/okf/reference/APACHE-2.0.txt",
    "skills/okf/reference/SPEC.md",
    "skills/okf/scripts/okf_init.py",
    "skills/okf/templates/concept.md",
    "skills/okf/templates/index.md",
    "skills/okf/templates/log.md",
    "skills/validate/scripts/okf_validate.py",
    "skills/visualize/scripts/okf_visualize.py",
)


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """A fake HOME and XDG folders, a fake project, and a faked okf download."""
    home = tmp_path / "home"
    data = tmp_path / "data"
    config = tmp_path / "config"
    project = tmp_path / "project"
    for folder in (home, data, config, project):
        folder.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    monkeypatch.chdir(project)

    def fake_fetch(url: str) -> str:
        if "api.github.com" in url:
            return json.dumps(
                {"tree": [{"path": p, "type": "blob"} for p in OKF_SUPPORT]}
            )
        if url.endswith("/SKILL.md"):
            return (
                f"---\ndescription: okf skill from {url}\n---\n\n"
                "The body. Run `${CLAUDE_SKILL_DIR}/scripts/okf_validate.py` to check.\n"
            )
        return f"okf skill downloaded from {url}\n"

    monkeypatch.setattr(installer, "fetch", fake_fetch)
    return SimpleNamespace(
        home=home,
        data=data,
        config=config,
        project=project,
        payload=data / "kmctl" / "opencode",
        configdir=config / "opencode",
    )


def _links_to(target: Path, folders: list[Path]) -> list[Path]:
    """Every symlink under ``folders`` whose target resolves to ``target``."""
    found = []
    for folder in folders:
        if not folder.is_dir():
            continue
        for path in folder.rglob("*"):
            if path.is_symlink() and path.resolve() == target.resolve():
                found.append(path)
    return found


def _run_install(env: SimpleNamespace, *args: str) -> None:
    installer.main(list(args))


def test_install_stages_the_payload(env: SimpleNamespace) -> None:
    """r8: the whole payload lands - skills copied and downloaded, agents converted, shim copied."""
    _run_install(env)
    payload = env.payload

    assert (payload / "kmctl.js").read_text() == SHIM.read_text()

    wiring = json.loads((payload / "wiring.json").read_text())
    assert wiring["okf_commit"] == OKF_COMMIT
    assert wiring["kmctl_version"] == cli_version()

    names = sorted(skill["name"] for skill in wiring["skills"])
    assert names == sorted((*KMCTL_SKILLS, *OKF_SKILLS))
    for skill in wiring["skills"]:
        staged = payload / skill["path"]
        assert staged.is_file(), f"{skill['name']} was not staged at {skill['path']}"
        if skill["name"] in OKF_SKILLS:
            assert OKF_COMMIT in staged.read_text(), (
                f"okf's {skill['name']} did not come from the pinned commit"
            )
        else:
            source = (
                ROOT
                / "packages"
                / "kmctl"
                / "apm"
                / ".apm"
                / "skills"
                / skill["name"]
                / "SKILL.md"
            )
            assert staged.read_text() == source.read_text()

    # Every wiring entry carries the skill's body as content - opencode
    # requires it - and ${CLAUDE_SKILL_DIR}, a Claude Code variable nothing in
    # opencode defines, became the staged skill folder.
    for skill in wiring["skills"]:
        assert skill["content"].strip(), f"{skill['name']} has no content body"
        assert "${CLAUDE_SKILL_DIR}" not in skill["content"], skill["name"]
        if skill["name"] in OKF_SKILLS:
            assert str(payload / "skills" / skill["name"]) in skill["content"], (
                f"{skill['name']}'s content does not name its staged folder"
            )

    # Support files: okf's tree entries staged beside SKILL.md, and kmctl
    # skills' references copied with their sources.
    for rel in OKF_SUPPORT:
        assert (payload / rel).is_file(), f"{rel} was not staged"
    for name in KMCTL_SKILLS:
        source_dir = ROOT / "packages" / "kmctl" / "apm" / ".apm" / "skills" / name
        references = source_dir / "references"
        if references.is_dir():
            for reference in sorted(references.rglob("*")):
                if reference.is_file():
                    staged = (
                        payload / "skills" / name / reference.relative_to(source_dir)
                    )
                    assert staged.read_bytes() == reference.read_bytes(), staged

    agents = {agent["id"]: agent for agent in wiring["agents"]}
    assert sorted(agents) == sorted(AGENTS)
    for agent in agents.values():
        assert agent["description"], agent
        assert agent["system"].strip(), agent
        assert "model" not in agent, f"the converted agent kept a model: {agent}"


def test_install_is_idempotent(env: SimpleNamespace) -> None:
    """r9: a second run changes nothing and errors nothing."""
    _run_install(env)
    before = {
        path.relative_to(env.payload): path.read_bytes()
        for path in sorted(env.payload.rglob("*"))
        if path.is_file()
    }
    link = env.configdir / "plugins" / "kmctl.js"
    _run_install(env)
    after = {
        path.relative_to(env.payload): path.read_bytes()
        for path in sorted(env.payload.rglob("*"))
        if path.is_file()
    }
    assert before == after
    assert link.is_symlink() and link.resolve() == (env.payload / "kmctl.js").resolve()


def test_uninstall_removes_exactly_what_install_created(env: SimpleNamespace) -> None:
    """r10: --uninstall removes the payload and the link, and nothing else."""
    _run_install(env)
    stranger = env.configdir / "opencode.json"
    stranger.parent.mkdir(parents=True, exist_ok=True)
    stranger.write_text('{"theme": "mine"}')

    _run_install(env, "--uninstall")

    assert not env.payload.exists()
    assert not (env.configdir / "plugins" / "kmctl.js").exists()
    assert stranger.read_text() == '{"theme": "mine"}'


def test_install_never_clobbers_files_it_did_not_write(env: SimpleNamespace) -> None:
    """r11: a pre-existing file the installer did not write keeps its content."""
    foreign = env.payload / "skills" / "okf" / "SKILL.md"
    foreign.parent.mkdir(parents=True)
    foreign.write_text("# my own okf skill, untouched\n")

    with pytest.raises(SystemExit) as exit_info:
        _run_install(env)
    assert "okf" in str(exit_info.value), exit_info.value
    assert foreign.read_text() == "# my own okf skill, untouched\n"
    assert [p for p in env.payload.rglob("*") if p.is_file()] == [foreign]


def test_exactly_one_plugin_link_exists(env: SimpleNamespace) -> None:
    """r12: project and user scope together would load the plugin twice; only one link exists."""
    _run_install(env)
    target = env.payload / "kmctl.js"
    folders = [env.configdir / "plugins", env.project / ".opencode" / "plugins"]
    links = _links_to(target, folders)
    assert len(links) == 1, f"expected one link, found {links}"


def test_dest_override_installs_into_the_given_directory(
    env: SimpleNamespace, tmp_path: Path
) -> None:
    """r18: --dest DIR puts the payload and the link in DIR, and writes nothing outside it."""
    dest = tmp_path / "dest"
    _run_install(env, "--dest", str(dest))

    assert (dest / "payload" / "kmctl.js").read_text() == SHIM.read_text()
    assert (dest / "payload" / "wiring.json").is_file()
    link = dest / "plugins" / "kmctl.js"
    assert (
        link.is_symlink()
        and link.resolve() == (dest / "payload" / "kmctl.js").resolve()
    )

    assert not env.payload.exists()
    assert not env.configdir.exists()
    assert list(env.data.iterdir()) == []


def test_a_relative_dest_makes_a_working_link(env: SimpleNamespace) -> None:
    """A relative --dest is taken from the working folder, in the link and in the skill bodies."""
    _run_install(env, "--dest", "out")

    dest = env.project / "out"
    link = dest / "plugins" / "kmctl.js"
    assert link.read_text() == SHIM.read_text()
    wiring = json.loads((dest / "payload" / "wiring.json").read_text())
    okf = next(s for s in wiring["skills"] if s["name"] == "okf")
    assert str(dest.resolve() / "payload" / "skills" / "okf") in okf["content"]

    _run_install(env, "--dest", "out")
    _run_install(env, "--dest", "out", "--uninstall")
    assert not link.is_symlink() and not (dest / "payload").exists()


def test_a_failed_download_writes_nothing(
    env: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A first install whose download fails leaves nothing a later one would refuse."""
    fetch = installer.fetch

    def failing_fetch(url: str) -> str:
        if "visualize" in url:
            raise OSError("no network")
        return fetch(url)

    monkeypatch.setattr(installer, "fetch", failing_fetch)
    with pytest.raises(OSError, match="no network"):
        _run_install(env)

    assert not env.payload.exists() and not env.configdir.exists()


def test_an_install_cut_short_while_writing_can_be_finished(
    env: SimpleNamespace, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A first install that stops between files is still the installer's own, even for a newer checkout."""
    write = installer._write

    def stops_at_skills(target: Path, data: bytes, actions: list[str]) -> None:
        if target.name == "SKILL.md":
            raise OSError("disk full")
        write(target, data, actions)

    with monkeypatch.context() as patch:
        patch.setattr(installer, "_write", stops_at_skills)
        with pytest.raises(OSError, match="disk full"):
            _run_install(env)
    assert (env.payload / "kmctl.js").is_file()
    newer = tmp_path / "newer.js"
    newer.write_text("// a newer shim\n")
    monkeypatch.setattr(installer, "SHIM", newer)

    _run_install(env)

    link = env.configdir / "plugins" / "kmctl.js"
    assert link.read_text() == "// a newer shim\n"


def test_rerun_upgrades_a_payload_install_created(
    env: SimpleNamespace, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """f2: re-running over an install this installer made replaces what changed."""
    _run_install(env)
    new_shim = tmp_path / "upgraded-kmctl.js"
    new_shim.write_text("// the shim, upgraded\n")
    monkeypatch.setattr(installer, "SHIM", new_shim)

    def upgraded_fetch(url: str) -> str:
        if "api.github.com" in url:
            return json.dumps(
                {"tree": [{"path": p, "type": "blob"} for p in OKF_SUPPORT]}
            )
        return "okf skill, upgraded\n"

    monkeypatch.setattr(installer, "fetch", upgraded_fetch)

    _run_install(env)

    assert (env.payload / "kmctl.js").read_text() == "// the shim, upgraded\n"
    assert "upgraded" in (env.payload / "skills" / "okf" / "SKILL.md").read_text()
    wiring = json.loads((env.payload / "wiring.json").read_text())
    assert wiring["okf_commit"] == OKF_COMMIT
    link = env.configdir / "plugins" / "kmctl.js"
    assert link.resolve() == (env.payload / "kmctl.js").resolve()


def test_install_refuses_a_plugin_link_pointing_elsewhere(
    env: SimpleNamespace, tmp_path: Path
) -> None:
    """f5: a symlink to somewhere else is not this install's; it is refused by name."""
    elsewhere = tmp_path / "someone-elses-plugin.js"
    elsewhere.write_text("// a plugin of someone else's\n")
    link = env.configdir / "plugins" / "kmctl.js"
    link.parent.mkdir(parents=True)
    link.symlink_to(elsewhere)

    with pytest.raises(SystemExit) as exit_info:
        _run_install(env)

    assert "somewhere else" in str(exit_info.value), exit_info.value
    assert link.resolve() == elsewhere
    assert elsewhere.read_text() == "// a plugin of someone else's\n"
    assert not env.payload.exists()


def test_install_refuses_a_plain_file_where_the_link_goes(env: SimpleNamespace) -> None:
    """A file at the link's path is refused by name before anything is staged."""
    link = env.configdir / "plugins" / "kmctl.js"
    link.parent.mkdir(parents=True)
    link.write_text("// my own plugin\n")

    with pytest.raises(SystemExit) as exit_info:
        _run_install(env)

    assert "non-symlink" in str(exit_info.value), exit_info.value
    assert link.read_text() == "// my own plugin\n"
    assert not env.payload.exists()


def test_uninstall_removes_a_dangling_link_pointing_at_the_payload(
    env: SimpleNamespace,
) -> None:
    """f5: a link left dangling by a removed payload is removed too."""
    _run_install(env)
    shutil.rmtree(env.payload)

    _run_install(env, "--uninstall")

    link = env.configdir / "plugins" / "kmctl.js"
    assert not link.exists() and not link.is_symlink()
