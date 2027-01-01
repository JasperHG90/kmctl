"""The release version: one source per package in its ``apm/apm.yml``, and ``scripts/release.py`` (ADR 0012, ADR 0045).

``packages/kmctl/pyproject.toml`` reads the version from ``packages/kmctl/apm/apm.yml``,
kmctl's APM package (ADR 0014), so a build needs no git history. ``scripts/release.py`` reads, writes and
compares that version for the release workflows, and points the docs' install
lines at the release tag. It never commits or tags.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts.release import (
    APM_DOC,
    APM_FILES,
    COPIER,
    DOC_FILES,
    HERMES_MANIFEST,
    HOOKS,
    KMAUDIT_CLAUDE,
    KMAUDIT_MANIFEST,
    MANIFEST,
    OLD_MANIFEST,
    OPENCODE_FILES,
    SHIM,
)

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "release.py"
#: kmctl's package, whose pyproject reads the version from its own apm/ (ADR 0045).
KMCTL = Path("packages/kmctl")
GIT = ["git", "-c", "user.email=o@e.com", "-c", "user.name=O"]
#: Every release after v0.12.2 builds kmctl from this folder (ADR 0044).
SUBDIRECTORY = "#subdirectory=packages/kmctl"
# The nine lines `set` points at the release tag, as they start in the docs.
INSTALL_RE = re.compile(
    r"^\s*uv tool install git\+https://github\.com/JasperHG90/kmctl(@[^\s#]+)?"
    r"(#subdirectory=packages/kmctl)?$",
    re.MULTILINE,
)
# The install hint in the opencode shim's INSTALL string, as it sits in the JS file.
SHIM_INSTALL_RE = re.compile(
    r"git\+https://github\.com/JasperHG90/kmctl(@v[^\s\"#]+)?(#subdirectory=packages/kmctl)?"
)
USES_RE = re.compile(r"^\s*- uses: JasperHG90/kmctl@(\S+)$", re.MULTILINE)
#: The git URL kmctl's own MCP server is installed from, before its ``@ref``.
KMCTL_SERVER = "git+https://github.com/JasperHG90/kmctl"


def _manifest_version(root: Path) -> str:
    """Return the version ``packages/kmctl/apm/apm.yml`` under ``root`` declares."""
    return _apm_version(root / MANIFEST)


def _build(project: Path, out: Path) -> list[str]:
    """Build ``project``'s wheel and sdist into ``out`` and return their file names."""
    res = subprocess.run(
        ["uv", "build", "-q", "-o", str(out), str(project)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    return sorted(p.name for p in out.iterdir() if p.suffix in (".whl", ".gz"))


def test_version_source_is_the_apm_package() -> None:
    """kmctl's ``pyproject.toml`` sets no fixed version; hatchling's regex source reads its apm/apm.yml."""
    data = tomllib.loads((ROOT / KMCTL / "pyproject.toml").read_text())
    manifest = "apm/apm.yml"
    assert KMCTL / manifest == MANIFEST

    assert "version" not in data["project"]
    assert "version" in data["project"]["dynamic"]
    source = data["tool"]["hatch"]["version"]
    assert source["source"] == "regex"
    assert source["path"] == manifest
    # A local uv run rebuilds kmctl when the manifest changes.
    assert {"file": manifest} in data["tool"]["uv"]["cache-keys"]
    assert {"file": "pyproject.toml"} in data["tool"]["uv"]["cache-keys"]


def test_version_source_builds_the_manifest_version(tmp_path: Path) -> None:
    """``uv build`` of kmctl's package gives a wheel and sdist at its apm.yml's version."""
    version = _manifest_version(ROOT)

    names = _build(ROOT / KMCTL, tmp_path)

    assert names == [f"kmctl-{version}-py3-none-any.whl", f"kmctl-{version}.tar.gz"]


def test_version_source_follows_a_changed_manifest(tmp_path: Path) -> None:
    """A copy of kmctl's package with its apm.yml at another version builds that version."""
    project = tmp_path / "project"
    project.mkdir()
    shutil.copytree(
        ROOT / KMCTL,
        project / KMCTL,
        ignore=shutil.ignore_patterns("__pycache__", "tests"),
    )
    _set_apm_version(project / MANIFEST, "9.8.7")

    names = _build(project / KMCTL, tmp_path / "dist")

    assert names == ["kmctl-9.8.7-py3-none-any.whl", "kmctl-9.8.7.tar.gz"]


def _repo(tmp_path: Path, version: str = "0.1.0") -> Path:
    """A git repository holding this repository's apm.yml files, copier.yml and the docs `set` edits."""
    root = tmp_path / "repo"
    for rel in (*APM_FILES, *DOC_FILES, SHIM, APM_DOC, COPIER, HOOKS):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, root / rel)
    for rel in APM_FILES:
        _set_apm_version(root / rel, version)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "init"], cwd=root, check=True)
    return root


def _apm_version(path: Path) -> str:
    """The top-level ``version:`` of the apm.yml at ``path``."""
    return str(yaml.safe_load(path.read_text())["version"])


def _set_apm_version(path: Path, version: str) -> None:
    """Rewrite the top-level ``version:`` line of the apm.yml at ``path``."""
    path.write_text(
        re.sub(
            r"^version: .*$",
            f"version: {version}",
            path.read_text(),
            flags=re.MULTILINE,
        )
    )


def _run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run ``scripts/release.py`` against ``root``."""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args, "--repo", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )


def _refs(root: Path) -> list[str | None]:
    """The refs the install lines name, in file order (None for no ref)."""
    refs: list[str | None] = []
    for rel in DOC_FILES:
        text = (root / rel).read_text()
        refs += [
            m.group(1)[1:] if m.group(1) else None for m in INSTALL_RE.finditer(text)
        ]
        refs += [m.group(1) for m in USES_RE.finditer(text)]
    return refs


def test_release_py_current_prints_the_manifest_version(tmp_path: Path) -> None:
    """``current`` prints packages/kmctl/apm/apm.yml's version and nothing else."""
    res = _run(_repo(tmp_path, version="0.2.0a1"), "current")

    assert res.returncode == 0, res.stderr
    assert res.stdout == "0.2.0a1\n"


def test_release_py_docs_start_with_nine_install_lines() -> None:
    """The docs this repository ships hold the nine lines `set` rewrites."""
    assert len(_refs(ROOT)) == 9


def test_release_py_set_writes_the_version_and_the_eight_doc_lines(
    tmp_path: Path,
) -> None:
    """``set`` writes the version, keeps the package apm.yml's other lines and pins each doc line.

    The target is far past any real release, so it never equals the repository's version.
    """
    root = _repo(tmp_path)
    before = yaml.safe_load(
        (root / MANIFEST)
        .read_text()
        .replace(f"@v{_manifest_version(ROOT)}#", "@v9.9.9#")
    )

    res = _run(root, "set", "9.9.9")

    assert res.returncode == 0, res.stderr
    assert yaml.safe_load((root / MANIFEST).read_text()) == {
        **before,
        "version": "9.9.9",
    }
    assert _kmctl_server_ref(root) == "v9.9.9"
    changed = set((root / MANIFEST).read_text().splitlines()) ^ set(
        (ROOT / MANIFEST).read_text().splitlines()
    )
    assert changed == {
        f"version: {_manifest_version(ROOT)}",
        "version: 9.9.9",
        f'        - "{KMCTL_SERVER}@v{_manifest_version(ROOT)}{SUBDIRECTORY}"',
        f'        - "{KMCTL_SERVER}@v9.9.9{SUBDIRECTORY}"',
    }
    assert _refs(root) == ["v9.9.9"] * 9
    assert res.stdout.splitlines() == [
        f"wrote {p}" for p in (*APM_FILES, *DOC_FILES, SHIM, APM_DOC, COPIER, HOOKS)
    ]


def test_release_py_set_pins_kmctl_s_install_line_in_its_package_readme(
    tmp_path: Path,
) -> None:
    """kmctl's install line lives in packages/kmctl/README.md, which set pins; the root README holds none."""
    root = _repo(tmp_path)

    res = _run(root, "set", "9.9.9")

    assert res.returncode == 0, res.stderr
    assert Path("README.md") not in DOC_FILES
    assert INSTALL_RE.search((ROOT / "README.md").read_text()) is None
    text = (root / "packages" / "kmctl" / "README.md").read_text()
    assert (
        "uv tool install git+https://github.com/JasperHG90/kmctl"
        "@v9.9.9#subdirectory=packages/kmctl\n" in text
    )


def test_release_py_set_pins_the_shim_install_hint(tmp_path: Path) -> None:
    """``set`` points the opencode shim's install hint at the tag, and a second ``set`` moves it; at or below the cutoff it carries no subdirectory."""
    root = _repo(tmp_path)

    assert _run(root, "set", "0.13.0").returncode == 0
    assert f"{KMCTL_SERVER}@v0.13.0{SUBDIRECTORY}" in (root / SHIM).read_text()

    assert _run(root, "set", "0.14.0rc1").returncode == 0
    assert f"{KMCTL_SERVER}@v0.14.0rc1{SUBDIRECTORY}" in (root / SHIM).read_text()

    assert _run(root, "set", "0.12.2").returncode == 0
    text = (root / SHIM).read_text()
    assert f'{KMCTL_SERVER}@v0.12.2"' in text
    assert f"{KMCTL_SERVER}@v0.12.2{SUBDIRECTORY}" not in text


def test_release_py_set_writes_the_hermes_plugin_version(tmp_path: Path) -> None:
    """``set`` writes the version into the Hermes plugin.yaml and keeps its other lines."""
    root = _repo(tmp_path)
    before = (root / HERMES_MANIFEST).read_text()

    res = _run(root, "set", "9.9.9")

    assert res.returncode == 0, res.stderr
    assert "\nversion: 0.1.0\n" in before
    assert (root / HERMES_MANIFEST).read_text() == before.replace(
        "\nversion: 0.1.0\n", "\nversion: 9.9.9\n"
    )


def test_release_py_set_refuses_a_shim_without_the_install_hint(
    tmp_path: Path,
) -> None:
    """With the shim's install hint gone, ``set`` exits nonzero and writes nothing."""
    root = _repo(tmp_path)
    shim = root / SHIM
    shim.write_text(SHIM_INSTALL_RE.sub("", shim.read_text()))
    before = {
        rel: (root / rel).read_text()
        for rel in (*APM_FILES, *DOC_FILES, SHIM, APM_DOC, COPIER, HOOKS)
    }

    res = _run(root, "set", "0.2.0")

    assert res.returncode == 1
    assert "found 0 of the 1 install hint" in res.stderr
    assert {rel: (root / rel).read_text() for rel in before} == before


def test_release_py_set_writes_the_apm_version_into_both_apm_yml_files(
    tmp_path: Path,
) -> None:
    """``set 0.2.0`` leaves every kmctl apm.yml file and the Hermes plugin.yaml at 0.2.0, the rest as it was."""
    root = _repo(tmp_path)
    before = {rel: (root / rel).read_text() for rel in APM_FILES}

    res = _run(root, "set", "0.2.0")

    assert res.returncode == 0, res.stderr
    assert _manifest_version(root) == "0.2.0"
    assert {rel.as_posix(): _apm_version(root / rel) for rel in APM_FILES} == {
        "apm.yml": "0.2.0",
        "packages/kmctl/apm/apm.yml": "0.2.0",
        "packages/kmctl/apm/claude/apm.yml": "0.2.0",
        "packages/kmctl/apm/antigravity/apm.yml": "0.2.0",
        "packages/kmctl/apm/plugin.yaml": "0.2.0",
    }
    assert not (root / OLD_MANIFEST).exists()
    server = f'        - "{KMCTL_SERVER}@v{{}}{SUBDIRECTORY}"'
    for rel, text in before.items():
        changed = set((root / rel).read_text().splitlines()) ^ set(text.splitlines())
        # The package's apm.yml also moves its MCP server to the new tag.
        pinned = (
            {server.format(_manifest_version(ROOT)), server.format("0.2.0")}
            if rel == MANIFEST
            else set()
        )
        assert changed == {"version: 0.1.0", "version: 0.2.0", *pinned}, rel
    assert _run(root, "current").stdout == "0.2.0\n"


def test_release_py_current_refuses_a_differing_apm_version(tmp_path: Path) -> None:
    """``current`` exits nonzero when the root apm.yml's version differs from the package's."""
    root = _repo(tmp_path, version="0.2.0")
    _set_apm_version(root / "apm.yml", "0.1.9")

    res = _run(root, "current")

    assert res.returncode == 1
    assert res.stdout == ""
    assert (
        "apm.yml has version 0.1.9 but packages/kmctl/apm/apm.yml has 0.2.0"
        in res.stderr
    )
    assert "scripts/release.py set 0.2.0" in res.stderr


def test_release_py_current_refuses_a_missing_apm_version(tmp_path: Path) -> None:
    """``current`` exits nonzero when the package's apm.yml is gone or the root apm.yml is.

    It never falls back to the old apm/apm.yml, which only ``manifest`` reads.
    """
    root = _repo(tmp_path)
    (root / "apm.yml").unlink()
    assert "apm.yml has version none" in _run(root, "current").stderr
    (root / OLD_MANIFEST).parent.mkdir()
    shutil.move(root / MANIFEST, root / OLD_MANIFEST)

    res = _run(root, "current")

    assert res.returncode == 1
    assert "packages/kmctl/apm/apm.yml has no top-level version: line" in res.stderr


def test_release_py_manifest_reads_a_before_commit_whose_root_apm_yml_differs(
    tmp_path: Path,
) -> None:
    """``manifest`` prints the package apm.yml's version even when the root apm.yml differs or is gone.

    release-tag.yml reads the before commit this way, so an old commit whose
    copies disagree still gives its version to ``compare``.
    """
    root = _repo(tmp_path, version="0.3.0")
    _set_apm_version(root / "apm.yml", "0.2.9")

    res = _run(root, "manifest")

    assert res.returncode == 0, res.stderr
    assert res.stdout == "0.3.0\n"
    (root / "apm.yml").unlink()
    assert _run(root, "manifest").stdout == "0.3.0\n"


def test_release_py_manifest_refuses_a_before_commit_with_no_version(
    tmp_path: Path,
) -> None:
    """``manifest`` exits nonzero and prints nothing when neither the moved nor the old apm.yml has a version."""
    root = _repo(tmp_path)
    (root / MANIFEST).unlink()

    res = _run(root, "manifest")

    assert res.returncode == 1
    assert res.stdout == ""
    assert "apm/apm.yml has no top-level version: line" in res.stderr


def test_release_py_manifest_falls_back_to_apm_yml_on_a_commit_before_the_move(
    tmp_path: Path,
) -> None:
    """On a commit from before ADR 0045, with apm/apm.yml and no packages/kmctl/apm, ``manifest`` reads apm/apm.yml.

    The first release after the move compares against such a commit.
    """
    root = _repo(tmp_path, version="0.12.2")
    shutil.move(root / MANIFEST.parent, root / "apm")
    _set_apm_version(root / "apm.yml", "0.11.0")
    assert (root / OLD_MANIFEST).is_file() and not (root / MANIFEST).exists()

    res = _run(root, "manifest")

    assert res.returncode == 0, res.stderr
    assert res.stdout == "0.12.2\n"
    _set_apm_version(root / OLD_MANIFEST, "0.12.1")
    assert _run(root, "manifest").stdout == "0.12.1\n"


def test_release_py_manifest_prefers_the_moved_apm_yml(tmp_path: Path) -> None:
    """With both files present, ``manifest`` reads packages/kmctl/apm/apm.yml, not apm/apm.yml."""
    root = _repo(tmp_path, version="0.13.0")
    (root / OLD_MANIFEST).parent.mkdir()
    shutil.copy(root / MANIFEST, root / OLD_MANIFEST)
    _set_apm_version(root / OLD_MANIFEST, "0.12.2")

    assert _run(root, "manifest").stdout == "0.13.0\n"


def test_release_py_set_moves_the_pins_from_an_older_tag(tmp_path: Path) -> None:
    """A second ``set`` replaces the older tag on every line instead of appending."""
    root = _repo(tmp_path)
    assert _run(root, "set", "0.2.0").returncode == 0

    res = _run(root, "set", "0.3.0rc1")

    assert res.returncode == 0, res.stderr
    assert _manifest_version(root) == "0.3.0rc1"
    assert _refs(root) == ["v0.3.0rc1"] * 9


def test_release_py_set_refuses_fewer_than_nine_doc_lines(tmp_path: Path) -> None:
    """With an install line gone, ``set`` exits nonzero and writes nothing."""
    root = _repo(tmp_path)
    readme = root / "packages" / "kmctl" / "README.md"
    readme.write_text(INSTALL_RE.sub("", readme.read_text()))
    before = {rel: (root / rel).read_text() for rel in (MANIFEST, *DOC_FILES)}

    res = _run(root, "set", "0.2.0")

    assert res.returncode == 1
    assert "found 8 of the 9 install lines" in res.stderr
    assert {rel: (root / rel).read_text() for rel in before} == before


@pytest.mark.parametrize(
    ("version", "needle"),
    [
        ("0.2", "X.Y.Z"),
        ("0.2.0-rc1", "canonical"),
        ("banana", "not a version"),
        ("0.2.0.dev3", "not a release"),
        ("0.2.0+local", "not a release"),
    ],
)
def test_release_py_set_refuses_an_invalid_version(
    tmp_path: Path, version: str, needle: str
) -> None:
    """A malformed or unreleasable version exits nonzero and changes no file."""
    root = _repo(tmp_path)

    res = _run(root, "set", version)

    assert res.returncode == 1
    assert needle in res.stderr
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    assert status.stdout == ""


@pytest.mark.parametrize(
    ("old", "new", "verdict"),
    [
        ("0.1.0", "0.2.0", "raised"),
        ("0.2.0a1", "0.2.0", "raised"),
        ("", "0.2.0", "raised"),
        ("0.2.0", "0.2.0", "same"),
        ("0.2.0", "0.1.9", "lowered"),
        ("0.2.0", "0.3.0.dev1", "skip"),
        ("0.2.0", "0.3.0+abc", "skip"),
        ("", "0.2.0.dev0", "skip"),
    ],
)
def test_release_py_compare(tmp_path: Path, old: str, new: str, verdict: str) -> None:
    """``compare OLD NEW`` says whether a push raised, kept or lowered the version."""
    res = _run(_repo(tmp_path), "compare", old, new)

    assert res.returncode == 0, res.stderr
    assert res.stdout == f"{verdict}\n"


@pytest.mark.parametrize(
    ("version", "code"),
    [("0.2.0a1", 0), ("0.2.0b2", 0), ("0.2.0rc1", 0), ("0.2.0", 1)],
)
def test_release_py_is_prerelease(tmp_path: Path, version: str, code: int) -> None:
    """``is-prerelease`` exits 0 for an a, b or rc version and 1 for a release."""
    assert _run(_repo(tmp_path), "is-prerelease", version).returncode == code


def test_release_py_set_never_commits_or_tags(tmp_path: Path) -> None:
    """``set`` leaves HEAD, the branches and the tags as they were."""
    root = _repo(tmp_path)

    def refs() -> str:
        return subprocess.run(
            ["git", "show-ref"], cwd=root, capture_output=True, text=True, check=True
        ).stdout

    before = refs()

    assert _run(root, "set", "0.2.0").returncode == 0

    assert refs() == before
    assert (
        subprocess.run(
            ["git", "tag"], cwd=root, capture_output=True, text=True, check=True
        ).stdout
        == ""
    )


def _hook_refs(root: Path) -> list[str]:
    """The refs the install hints in the Claude hook script name."""
    text = (root / HOOKS).read_text()
    return re.findall(
        r"git\+https://github\.com/JasperHG90/kmctl@(v[0-9a-z.]+?)"
        r"(?:#subdirectory=packages/kmctl)?\.?'",
        text,
    )


def test_release_py_set_rewrites_the_hook_script_ref(tmp_path: Path) -> None:
    """``set`` points both install hints in the Claude hook script at the new tag, and a second ``set`` moves them; the hints live in the script, since hooks.json only runs it."""
    root = _repo(tmp_path)
    assert HOOKS.as_posix() == "packages/kmctl/apm/claude/kmctl-briefing.sh"

    assert _run(root, "set", "0.2.0").returncode == 0
    assert _hook_refs(root) == ["v0.2.0"] * 2
    res = _run(root, "set", "0.3.0rc1")

    assert res.returncode == 0, res.stderr
    assert _hook_refs(root) == ["v0.3.0rc1"] * 2
    assert f"wrote {HOOKS}" in res.stdout.splitlines()


def test_release_py_set_keeps_the_install_subdirectory(tmp_path: Path) -> None:
    """Each install line and hook hint ``set`` pins builds from packages/kmctl, once, after one set or two."""
    root = _repo(tmp_path)
    for rel in (*DOC_FILES, APM_DOC, HOOKS):
        # A line without the fragment, as before the move, gains it.
        path = root / rel
        path.write_text(path.read_text().replace(SUBDIRECTORY, ""))

    for version in ("0.13.0", "0.14.0rc1"):
        assert _run(root, "set", version).returncode == 0
        installs = [
            m
            for rel in (*DOC_FILES, APM_DOC)
            for m in INSTALL_RE.finditer((root / rel).read_text())
        ]
        assert len(installs) == 5
        for m in installs:
            assert (m.group(1), m.group(2)) == (f"@v{version}", SUBDIRECTORY)
        assert _hook_refs(root) == [f"v{version}"] * 2
        hooks = (root / HOOKS).read_text()
        assert hooks.count(f"@v{version}{SUBDIRECTORY}") == 2
        assert SUBDIRECTORY * 2 not in hooks


@pytest.mark.parametrize("version", ["0.12.2", "0.12.2rc1", "0.12.1"])
def test_release_py_set_at_or_below_the_cutoff_writes_no_subdirectory(
    tmp_path: Path, version: str
) -> None:
    """A release up to v0.12.2 built from the root, so set writes no fragment, and removes one it finds (subdirectory)."""
    root = _repo(tmp_path)
    assert _run(root, "set", "0.13.0").returncode == 0

    assert _run(root, "set", version).returncode == 0

    installs = [
        m
        for rel in (*DOC_FILES, APM_DOC)
        for m in INSTALL_RE.finditer((root / rel).read_text())
    ]
    assert len(installs) == 5
    for m in installs:
        assert (m.group(1), m.group(2)) == (f"@v{version}", None)
    hooks = (root / HOOKS).read_text()
    assert SUBDIRECTORY not in hooks
    assert hooks.count(f"@v{version}") == 2


def test_release_py_cutoff_is_plugin_s() -> None:
    """release.py and kmctl.plugin name the same last root release (cutoff)."""
    from kmctl.plugin import LAST_ROOT_RELEASE as plugin_cutoff
    from scripts.release import LAST_ROOT_RELEASE

    assert LAST_ROOT_RELEASE == plugin_cutoff


def _kmctl_ref_default(root: Path) -> str:
    """The default of copier.yml's kmctl_ref question at ``root``."""
    return str(yaml.safe_load((root / COPIER).read_text())["kmctl_ref"]["default"])


def test_release_py_set_moves_the_copier_default(tmp_path: Path) -> None:
    """``set`` writes kmctl_ref's default as the release tag and changes no other copier.yml line."""
    root = _repo(tmp_path)
    old = _kmctl_ref_default(root)

    res = _run(root, "set", "0.7.0rc1")

    assert res.returncode == 0, res.stderr
    assert _kmctl_ref_default(root) == "v0.7.0rc1"
    changed = set((root / COPIER).read_text().splitlines()) ^ set(
        (ROOT / COPIER).read_text().splitlines()
    )
    assert changed == {f"  default: {old}", "  default: v0.7.0rc1"}
    assert f"wrote {COPIER}" in res.stdout.splitlines()


def test_release_py_set_refuses_a_copier_yml_without_the_default(
    tmp_path: Path,
) -> None:
    """With no kmctl_ref default in copier.yml, ``set`` names copier.yml and writes no file."""
    root = _repo(tmp_path)
    copier = root / COPIER
    copier.write_text(
        "\n".join(
            line
            for line in copier.read_text().splitlines()
            if line != f"  default: {_kmctl_ref_default(ROOT)}"
        )
        + "\n"
    )
    subprocess.run([*GIT, "commit", "-qam", "drop the default"], cwd=root, check=True)

    res = _run(root, "set", "0.7.0")

    assert res.returncode == 1
    assert "copier.yml has no kmctl_ref question with a default: line" in res.stderr
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    assert status.stdout == ""


#: kmaudit's package, whose pyproject reads the version from its apm/apm.yml.
KMAUDIT = Path("packages/kmaudit")
#: kmaudit's commands reference, whose tracing install line kmaudit set pins.
KMAUDIT_DOCS = Path("docs/reference/kmaudit-commands.md")
#: The git URL kmaudit's MCP server is installed from, before its ``@ref``.
KMAUDIT_SERVER = "git+https://github.com/JasperHG90/kmctl"


def _kmaudit_server_ref(root: Path) -> str:
    """The ref the kmaudit MCP server in ``root``'s kmaudit apm.yml installs from."""
    data = yaml.safe_load((root / KMAUDIT_MANIFEST).read_text())
    [server] = [s for s in data["dependencies"]["mcp"] if s["name"] == "kmaudit"]
    [source] = [a for a in server["args"] if a.startswith(KMAUDIT_SERVER)]
    return source.removeprefix(f"{KMAUDIT_SERVER}@").split("#")[0]


def test_kmaudit_version_source_is_its_apm_package() -> None:
    """kmaudit's pyproject sets no fixed version; hatchling's regex source reads its apm/apm.yml, as kmctl's does."""
    data = tomllib.loads((ROOT / KMAUDIT / "pyproject.toml").read_text())

    assert "version" not in data["project"]
    assert "version" in data["project"]["dynamic"]
    source = data["tool"]["hatch"]["version"]
    assert source["source"] == "regex"
    assert source["path"] == "apm/apm.yml"
    assert KMAUDIT / source["path"] == KMAUDIT_MANIFEST
    kmctl = tomllib.loads((ROOT / KMCTL / "pyproject.toml").read_text())
    assert source["pattern"] == kmctl["tool"]["hatch"]["version"]["pattern"]
    # A local uv run rebuilds kmaudit when the file changes.
    assert {"file": "apm/apm.yml"} in data["tool"]["uv"]["cache-keys"]
    assert not (ROOT / KMAUDIT / "VERSION").exists()


def test_kmaudit_version_is_not_copied_into_the_lock() -> None:
    """uv.lock holds no version for kmaudit, so a bump never has to re-lock."""
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    [entry] = [p for p in lock["package"] if p["name"] == "kmaudit"]

    assert "version" not in entry


def test_kmaudit_current_reads_its_apm_yml_and_a_dev_version_is_skipped(
    tmp_path: Path,
) -> None:
    """``current --package kmaudit`` prints its apm.yml's version, and compare skips a .dev version, so a dev push releases nothing."""
    current = _run(ROOT, "--package", "kmaudit", "current")
    verdict = _run(ROOT, "compare", "", "0.1.0.dev0")

    assert current.returncode == 0, current.stderr
    assert current.stdout == f"{_apm_version(ROOT / KMAUDIT_MANIFEST)}\n"
    assert verdict.stdout == "skip\n"


def test_kmaudit_version_builds_the_file_s_version(tmp_path: Path) -> None:
    """A copy of kmaudit's package with its apm.yml at 9.8.7 builds 9.8.7, and current prints it."""
    project = tmp_path / "project"
    shutil.copytree(
        ROOT / KMAUDIT,
        project / KMAUDIT,
        ignore=shutil.ignore_patterns("__pycache__", "tests"),
    )
    _set_apm_version(project / KMAUDIT_MANIFEST, "9.8.7")

    names = _build(project / KMAUDIT, tmp_path / "dist")

    assert names == ["kmaudit-9.8.7-py3-none-any.whl", "kmaudit-9.8.7.tar.gz"]
    assert _run(project, "--package", "kmaudit", "current").stdout == "9.8.7\n"


def _kmaudit_repo(tmp_path: Path) -> Path:
    """``_repo`` plus kmaudit's two apm.yml files, README and commands reference, committed."""
    root = _repo(tmp_path)
    for rel in (KMAUDIT_MANIFEST, KMAUDIT_CLAUDE, KMAUDIT / "README.md", KMAUDIT_DOCS):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, root / rel)
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "kmaudit"], cwd=root, check=True)
    return root


def _changed(root: Path) -> set[str]:
    """The paths ``git status`` shows as changed under ``root``."""
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return {line[3:] for line in status.stdout.splitlines()}


def test_package_aware_kmaudit_set_writes_only_its_files(tmp_path: Path) -> None:
    """``--package kmaudit set`` writes its apm.yml files' version and pins the README's and docs/reference/kmaudit-commands.md's install lines to kmaudit-vX.Y.Z."""
    root = _kmaudit_repo(tmp_path)

    res = _run(root, "--package", "kmaudit", "set", "0.2.0")

    assert res.returncode == 0, res.stderr
    assert res.stdout.splitlines() == [
        f"wrote {KMAUDIT_MANIFEST}",
        f"wrote {KMAUDIT_CLAUDE}",
        f"wrote {KMAUDIT / 'README.md'}",
        f"wrote {KMAUDIT_DOCS}",
    ]
    assert _changed(root) == {
        KMAUDIT_MANIFEST.as_posix(),
        KMAUDIT_CLAUDE.as_posix(),
        (KMAUDIT / "README.md").as_posix(),
        KMAUDIT_DOCS.as_posix(),
    }
    assert (
        "uv tool install --force 'kmaudit[tracing] @ git+https://github.com/JasperHG90/kmctl"
        "@kmaudit-v0.2.0#subdirectory=packages/kmaudit'"
        in (root / KMAUDIT_DOCS).read_text()
    )
    before = (ROOT / KMAUDIT_MANIFEST).read_text().splitlines()
    after = (root / KMAUDIT_MANIFEST).read_text().splitlines()
    live = _apm_version(ROOT / KMAUDIT_MANIFEST)
    # The tree's own server ref: the release it is at, or for a .dev version
    # the release it leads to.
    live_ref = f"kmaudit-v{live.split('.dev')[0]}"
    assert set(before) - set(after) == {
        f"version: {live}",
        f'        - "{KMAUDIT_SERVER}@{live_ref}#subdirectory=packages/kmaudit"',
    }
    assert set(after) - set(before) == {
        "version: 0.2.0",
        f'        - "{KMAUDIT_SERVER}@kmaudit-v0.2.0#subdirectory=packages/kmaudit"',
    }
    assert _kmaudit_server_ref(root) == "kmaudit-v0.2.0"
    claude = yaml.safe_load((root / KMAUDIT_CLAUDE).read_text())
    assert claude["version"] == "0.2.0"
    assert (
        "uv tool install 'kmaudit @ git+https://github.com/JasperHG90/kmctl"
        "@kmaudit-v0.2.0#subdirectory=packages/kmaudit'"
        in (root / KMAUDIT / "README.md").read_text()
    )
    assert _run(root, "--package", "kmaudit", "current").stdout == "0.2.0\n"
    assert _run(root, "current").stdout == "0.1.0\n"


def test_package_aware_kmaudit_set_moves_an_older_pin(tmp_path: Path) -> None:
    """A second kmaudit release moves the README pin and the MCP server's ref from the older kmaudit-v tag."""
    root = _kmaudit_repo(tmp_path)

    assert _run(root, "--package", "kmaudit", "set", "0.2.0").returncode == 0
    assert _run(root, "set", "0.3.0", "--package", "kmaudit").returncode == 0

    text = (root / KMAUDIT / "README.md").read_text()
    assert "@kmaudit-v0.3.0#subdirectory=packages/kmaudit'" in text
    assert "kmaudit-v0.2.0" not in text
    assert _kmaudit_server_ref(root) == "kmaudit-v0.3.0"
    assert "kmaudit-v0.2.0" not in (root / KMAUDIT_MANIFEST).read_text()


def test_kmaudit_server_ref_is_the_next_tag_while_unreleased() -> None:
    """At a .dev version, the server names the tag the coming release gets, which set then keeps."""
    from packaging.version import Version

    version = Version(_apm_version(ROOT / KMAUDIT_MANIFEST) or "")

    assert _kmaudit_server_ref(ROOT) == f"kmaudit-v{version.base_version}"


def test_package_aware_kmaudit_set_refuses_an_apm_yml_without_the_server(
    tmp_path: Path,
) -> None:
    """With no kmaudit MCP server to pin in its apm.yml, kmaudit set writes nothing and names the file."""
    root = _kmaudit_repo(tmp_path)
    manifest = root / KMAUDIT_MANIFEST
    manifest.write_text(manifest.read_text().replace(KMAUDIT_SERVER, "kmaudit"))
    subprocess.run([*GIT, "commit", "-qam", "drop"], cwd=root, check=True)

    res = _run(root, "--package", "kmaudit", "set", "0.2.0")

    assert res.returncode == 1
    assert f"{KMAUDIT_MANIFEST} declares no kmaudit MCP server" in res.stderr
    assert _changed(root) == set()


@pytest.mark.parametrize("drop", ["file", "version"])
def test_package_aware_kmaudit_set_refuses_a_missing_claude_sub_package(
    tmp_path: Path, drop: str
) -> None:
    """With the claude sub-package's apm.yml gone or versionless, kmaudit set writes nothing and names it."""
    root = _kmaudit_repo(tmp_path)
    claude = root / KMAUDIT_CLAUDE
    if drop == "file":
        claude.unlink()
    else:
        claude.write_text(
            re.sub(r"^version: .*\n", "", claude.read_text(), flags=re.MULTILINE)
        )
    subprocess.run([*GIT, "commit", "-qam", "drop"], cwd=root, check=True)

    res = _run(root, "--package", "kmaudit", "set", "0.2.0")

    assert res.returncode == 1
    assert (
        f"{KMAUDIT_CLAUDE} is missing or has no top-level version: line" in res.stderr
    )
    assert _changed(root) == set()


def test_package_aware_kmaudit_set_refuses_a_readme_without_the_install_line(
    tmp_path: Path,
) -> None:
    """With no install line to pin, ``--package kmaudit set`` writes nothing and names the file."""
    root = _kmaudit_repo(tmp_path)
    (root / KMAUDIT / "README.md").write_text("# kmaudit\n")
    subprocess.run([*GIT, "commit", "-qam", "drop"], cwd=root, check=True)

    res = _run(root, "--package", "kmaudit", "set", "0.2.0")

    assert res.returncode == 1
    assert "README.md" in res.stderr
    assert _changed(root) == set()


def test_package_aware_kmaudit_set_refuses_docs_without_the_tracing_install_line(
    tmp_path: Path,
) -> None:
    """With the tracing install line gone from the commands reference, kmaudit set writes nothing (install hints)."""
    root = _kmaudit_repo(tmp_path)
    docs = root / KMAUDIT_DOCS
    docs.write_text(
        "\n".join(
            ln for ln in docs.read_text().splitlines() if "kmaudit[tracing] @" not in ln
        )
    )
    subprocess.run([*GIT, "commit", "-qam", "drop"], cwd=root, check=True)

    res = _run(root, "--package", "kmaudit", "set", "0.2.0")

    assert res.returncode == 1
    assert "commands.md" in res.stderr
    assert _changed(root) == set()


def test_package_aware_kmctl_set_is_unchanged(tmp_path: Path) -> None:
    """``--package kmctl set`` writes what ``set`` always has, and never kmaudit's files."""
    root = _kmaudit_repo(tmp_path)

    res = _run(root, "--package", "kmctl", "set", "0.2.0")

    assert res.returncode == 0, res.stderr
    assert res.stdout.splitlines() == [
        f"wrote {p}" for p in (*APM_FILES, *DOC_FILES, SHIM, APM_DOC, COPIER, HOOKS)
    ]
    assert _changed(root) == {
        p.as_posix() for p in (*APM_FILES, *DOC_FILES, SHIM, APM_DOC, COPIER, HOOKS)
    }
    for args in (("current",), ("manifest",)):
        assert _run(root, "--package", "kmctl", *args).stdout == "0.2.0\n"
        assert _run(root, *args).stdout == "0.2.0\n"


@pytest.mark.parametrize(
    ("args", "tag"),
    [
        (("tag", "0.2.0"), "v0.2.0"),
        (("--package", "kmctl", "tag", "0.2.0rc1"), "v0.2.0rc1"),
        (("--package", "kmaudit", "tag", "0.2.0"), "kmaudit-v0.2.0"),
    ],
)
def test_package_aware_tag_names_the_family(
    tmp_path: Path, args: tuple[str, ...], tag: str
) -> None:
    """``tag VERSION`` prints the package's tag: vX.Y.Z for kmctl, kmaudit-vX.Y.Z for kmaudit."""
    res = _run(tmp_path, *args)

    assert res.returncode == 0, res.stderr
    assert res.stdout == f"{tag}\n"


def test_package_aware_tag_refuses_an_unreleasable_version(tmp_path: Path) -> None:
    """A .dev version has no tag."""
    res = _run(tmp_path, "--package", "kmaudit", "tag", "0.1.0.dev0")

    assert res.returncode == 1
    assert "0.1.0.dev0" in res.stderr


def test_package_aware_kmaudit_set_refuses_an_apm_yml_with_no_version(
    tmp_path: Path,
) -> None:
    """``--package kmaudit set`` writes nothing when kmaudit's apm.yml has no ``version:`` line."""
    root = _kmaudit_repo(tmp_path)
    manifest = root / KMAUDIT_MANIFEST
    manifest.write_text(
        re.sub(r"^version: .*\n", "", manifest.read_text(), flags=re.MULTILINE)
    )
    subprocess.run([*GIT, "commit", "-qam", "drop version"], cwd=root, check=True)

    res = _run(root, "--package", "kmaudit", "set", "0.2.0")

    assert res.returncode == 1
    assert f"{KMAUDIT_MANIFEST} has no top-level version: line" in res.stderr
    assert _changed(root) == set()
    assert _run(root, "--package", "kmaudit", "manifest").returncode == 1


# kmctl's own MCP server, pinned to the release tag --------------------------------


def _kmctl_server_ref(root: Path) -> str:
    """The ref kmctl's MCP server in ``root``'s kmctl apm.yml installs from."""
    data = yaml.safe_load((root / MANIFEST).read_text())
    [server] = [s for s in data["dependencies"]["mcp"] if s["name"] == "kmctl"]
    [source] = [a for a in server["args"] if a.startswith(KMCTL_SERVER)]
    assert source.endswith(SUBDIRECTORY), source
    return source.removeprefix(f"{KMCTL_SERVER}@").split("#")[0]


def test_release_kmctl_mcp_server_ref_is_the_package_version() -> None:
    """The tree's kmctl server runs the release its apm.yml names, which kmctl doctor expects."""
    assert _kmctl_server_ref(ROOT) == f"v{_manifest_version(ROOT)}"


def test_release_py_set_pins_the_kmctl_mcp_server(tmp_path: Path) -> None:
    """``set`` moves the server's tag with the version, from one release to the next."""
    root = _repo(tmp_path)

    assert _run(root, "set", "0.2.0").returncode == 0
    assert _kmctl_server_ref(root) == "v0.2.0"
    assert _run(root, "set", "0.3.0rc1").returncode == 0
    assert _kmctl_server_ref(root) == "v0.3.0rc1"


def test_release_py_set_refuses_a_manifest_without_the_kmctl_mcp_server(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path)
    manifest = root / MANIFEST
    manifest.write_text(manifest.read_text().replace(f"{KMCTL_SERVER}@", "other@"))
    before = {p: (root / p).read_text() for p in (*APM_FILES, *DOC_FILES)}

    res = _run(root, "set", "0.2.0")

    assert res.returncode == 1
    assert f"{MANIFEST} declares no kmctl MCP server" in res.stderr
    assert {p: (root / p).read_text() for p in (*APM_FILES, *DOC_FILES)} == before


# The shared check (ADR 0081): does a commit range only raise one package's
# version, or only edit one tag's notes file? release.yml asks it before it
# posts the required statuses, and CI asks it before it skips its jobs.

#: The files ``apm install`` rewrites here after a kmctl bump.
APM_INSTALL = (
    ".mcp.json",
    "apm.lock.yaml",
    ".claude/hooks/claude/apm.yml",
    ".claude/hooks/claude/kmctl-briefing.sh",
)
#: The v2.1.0 version pull request's merge, whose first parent is main before it.
V2_1_0_MERGE = "a85df003"


def _git(root: Path, *args: str) -> str:
    """Run git in ``root`` and return its output, stripped."""
    return subprocess.run(
        [*GIT, "-C", str(root), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


def _commit(root: Path, subject: str) -> str:
    """Stage everything under ``root``, commit it as ``subject`` and return the commit."""
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", subject)
    return _git(root, "rev-parse", "HEAD")


def _release_repo(tmp_path: Path) -> Path:
    """``_kmaudit_repo`` plus the files ``apm install`` writes, so either package can be bumped."""
    root = _kmaudit_repo(tmp_path)
    for rel in APM_INSTALL:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(f"{rel} at 0.1.0\n")
    _commit(root, "apm install")
    return root


def _next_kmaudit() -> str:
    """A kmaudit version above the one this repository's kmaudit apm.yml holds."""
    major = int(_apm_version(ROOT / KMAUDIT_MANIFEST).split(".")[0])
    return f"{major + 1}.0.0"


def _bump(root: Path, package: str, version: str) -> tuple[str, str]:
    """Commit what release.yml's bump commits for ``package``; return (base, head)."""
    base = _git(root, "rev-parse", "HEAD")
    res = _run(root, "--package", package, "set", version)
    assert res.returncode == 0, res.stderr
    if package == "kmctl":
        for rel in APM_INSTALL:
            (root / rel).write_text(f"{rel} at {version}\n")
    prefix = "v" if package == "kmctl" else "kmaudit-v"
    notes = root / ".github" / "release-notes" / f"{prefix}{version}.md"
    notes.parent.mkdir(parents=True, exist_ok=True)
    notes.write_text(f"# {prefix}{version}\n")
    return base, _commit(root, f"release: {prefix}{version}")


def test_shared_check_passes_a_kmctl_bump(tmp_path: Path) -> None:
    """A range holding kmctl's set, the apm install files and v0.2.0's notes passes and prints the tag."""
    root = _release_repo(tmp_path)
    base, head = _bump(root, "kmctl", "0.2.0")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 0, res.stderr
    assert res.stdout == "v0.2.0\n"


def test_shared_check_passes_a_kmaudit_bump(tmp_path: Path) -> None:
    """A range holding kmaudit's set and its tag's notes passes and prints kmaudit's tag."""
    root = _release_repo(tmp_path)
    version = _next_kmaudit()
    base, head = _bump(root, "kmaudit", version)

    res = _run(root, "check-range", base, head)

    assert res.returncode == 0, res.stderr
    assert res.stdout == f"kmaudit-v{version}\n"


def test_shared_check_passes_a_bump_then_a_notes_edit(tmp_path: Path) -> None:
    """A merged version pull request with a notes edit on top still passes as one range."""
    root = _release_repo(tmp_path)
    base, _ = _bump(root, "kmctl", "0.2.0")
    notes = root / ".github" / "release-notes" / "v0.2.0.md"
    notes.write_text(notes.read_text() + "- one more change\n")
    head = _commit(root, "release: edit the v0.2.0 notes")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 0, res.stderr


def _extra_file(root: Path) -> None:
    """Add a file no bump writes."""
    (root / "packages" / "kmctl" / "src.py").parent.mkdir(parents=True, exist_ok=True)
    (root / "packages" / "kmctl" / "src.py").write_text("print('hi')\n")


def _hand_edit_in_a_bump_file(root: Path) -> None:
    """Change a line set never writes in a file it does write."""
    with (root / COPIER).open("a") as fh:
        fh.write("# a hand edit\n")


def _other_notes(root: Path) -> None:
    """Add another tag's notes file."""
    (root / ".github" / "release-notes" / "v0.1.9.md").write_text("# v0.1.9\n")


@pytest.mark.parametrize(
    "spoil", [_extra_file, _hand_edit_in_a_bump_file, _other_notes]
)
def test_shared_check_refuses_a_bump_with_more_in_it(
    tmp_path: Path, spoil: Any
) -> None:
    """A bump range that adds another file, edits a bump file by hand or holds another tag's notes is refused."""
    root = _release_repo(tmp_path)
    base, _ = _bump(root, "kmctl", "0.2.0")
    spoil(root)
    head = _commit(root, "and more")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 1
    assert "release: refused:" in res.stderr


@pytest.mark.parametrize("rel", OPENCODE_FILES)
def test_shared_check_refuses_a_bump_that_adds_an_opencode_file(
    tmp_path: Path, rel: Path
) -> None:
    """A bump that brings in a file set writes, which its base lacks, is refused, whatever it holds."""
    root = _release_repo(tmp_path)
    _git(root, "rm", "-q", rel.as_posix())
    _commit(root, f"drop {rel}")
    base, _ = _bump(root, "kmctl", "0.2.0")
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text("anything\n")
    head = _commit(root, f"add {rel}")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 1
    assert f"{base} has no {rel}" in res.stderr


def test_shared_check_passes_a_bump_from_before_the_opencode_route(
    tmp_path: Path,
) -> None:
    """A range whose ends both lack the opencode files passes."""
    root = _release_repo(tmp_path)
    _git(root, "rm", "-q", *(rel.as_posix() for rel in OPENCODE_FILES))
    _commit(root, "before the opencode route")
    base, head = _bump(root, "kmctl", "0.2.0")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 0, res.stderr


def test_shared_check_passes_a_bump_from_before_the_hermes_plugin(
    tmp_path: Path,
) -> None:
    """A range whose ends both lack the Hermes plugin.yaml, and only it, passes."""
    root = _release_repo(tmp_path)
    _git(root, "rm", "-q", HERMES_MANIFEST.as_posix())
    _commit(root, "before the Hermes plugin")
    base, head = _bump(root, "kmctl", "0.2.0")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 0, res.stderr


@pytest.mark.parametrize("rel", [MANIFEST, DOC_FILES[0]])
def test_shared_check_refuses_a_base_without_a_required_file(
    tmp_path: Path, rel: Path
) -> None:
    """A base without a file every release holds is refused by name, not with a traceback."""
    root = _release_repo(tmp_path)
    text = (root / rel).read_text()
    _git(root, "rm", "-q", rel.as_posix())
    base = _commit(root, f"drop {rel}")
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text)
    _, head = _bump(root, "kmctl", "0.2.0")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 1
    assert f"release: refused: {base} has no {rel}" in res.stderr


def test_shared_check_refuses_an_install_doc_edit_without_a_raise(
    tmp_path: Path,
) -> None:
    """Pinning an install doc and adding notes, with the version left alone, is refused."""
    root = _release_repo(tmp_path)
    base = _git(root, "rev-parse", "HEAD")
    doc = root / DOC_FILES[0]
    doc.write_text(INSTALL_RE.sub(lambda m: m.group(0) + "x", doc.read_text()))
    notes = root / ".github" / "release-notes" / "v0.1.0.md"
    notes.parent.mkdir(parents=True)
    notes.write_text("# v0.1.0\n")
    head = _commit(root, "pin the docs")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 1
    assert "raises no package's version" in res.stderr


def test_shared_check_refuses_a_bump_without_its_notes(tmp_path: Path) -> None:
    """A bump range that names no notes file for its tag is refused."""
    root = _release_repo(tmp_path)
    base, _ = _bump(root, "kmctl", "0.2.0")
    _git(root, "rm", "-q", ".github/release-notes/v0.2.0.md")
    head = _commit(root, "drop the notes")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 1
    assert ".github/release-notes/v0.2.0.md" in res.stderr


def test_shared_check_refuses_two_packages_raised(tmp_path: Path) -> None:
    """A range that raises both packages' versions is refused."""
    root = _release_repo(tmp_path)
    base, _ = _bump(root, "kmctl", "0.2.0")
    _bump(root, "kmaudit", _next_kmaudit())
    head = _git(root, "rev-parse", "HEAD")

    res = _run(root, "check-range", base, head)

    assert res.returncode == 1
    assert "raises 2 packages' versions" in res.stderr


def test_shared_check_refuses_a_base_that_is_no_ancestor(tmp_path: Path) -> None:
    """A range whose base is not an ancestor of its head (a force push) is refused in both modes."""
    root = _release_repo(tmp_path)
    start = _git(root, "rev-parse", "HEAD")
    _, head = _bump(root, "kmctl", "0.2.0")
    _git(root, "checkout", "-q", "-b", "side", start)
    (root / "side.txt").write_text("side\n")
    side = _commit(root, "side")

    bump = _run(root, "check-range", side, head)
    notes = _run(root, "check-range", "--notes", "v0.2.0", side, head)

    for res in (bump, notes):
        assert res.returncode == 1
        assert "is not an ancestor of" in res.stderr


@pytest.mark.integration
def test_shared_check_passes_the_real_v2_1_0_version_pull_request() -> None:
    """The v2.1.0 version pull request's merge, against main before it, passes as kmctl's v2.1.0.

    It reads this repository's real history, so it needs a full clone: CI's
    starter job checks out with fetch-depth 0 and runs it with the
    integration tier.
    """
    known = subprocess.run(
        ["git", "-C", str(ROOT), "cat-file", "-e", f"{V2_1_0_MERGE}^{{commit}}"],
        capture_output=True,
        check=False,
    )
    assert known.returncode == 0, (
        f"this clone does not hold {V2_1_0_MERGE}; fetch the full history"
    )

    res = _run(ROOT, "check-range", f"{V2_1_0_MERGE}^1", V2_1_0_MERGE)

    assert res.returncode == 0, res.stderr
    assert res.stdout == "v2.1.0\n"


def _notes_edit(root: Path) -> tuple[str, str]:
    """Bump kmctl to 0.2.0, then commit an edit to its notes; return (bump, edit)."""
    _, bumped = _bump(root, "kmctl", "0.2.0")
    notes = root / ".github" / "release-notes" / "v0.2.0.md"
    notes.write_text(notes.read_text() + "- one more change\n")
    return bumped, _commit(root, "release: edit the v0.2.0 notes")


def test_shared_check_notes_mode_passes_an_edit_to_the_tag_s_notes(
    tmp_path: Path,
) -> None:
    """In notes mode, a range touching only the branch tag's notes file passes."""
    root = _release_repo(tmp_path)
    base, head = _notes_edit(root)

    res = _run(root, "check-range", "--notes", "v0.2.0", base, head)

    assert res.returncode == 0, res.stderr


@pytest.mark.parametrize(
    "spoil", [_extra_file, _hand_edit_in_a_bump_file, _other_notes]
)
def test_shared_check_notes_mode_refuses_anything_else(
    tmp_path: Path, spoil: Any
) -> None:
    """In notes mode, a range that also adds a file, edits a bump file or another tag's notes is refused."""
    root = _release_repo(tmp_path)
    base, _ = _notes_edit(root)
    spoil(root)
    head = _commit(root, "and more")

    res = _run(root, "check-range", "--notes", "v0.2.0", base, head)

    assert res.returncode == 1
    assert "release: refused:" in res.stderr


def test_shared_check_notes_mode_refuses_another_tag(tmp_path: Path) -> None:
    """In notes mode, the tag must be the one whose notes the range edits, and a real tag."""
    root = _release_repo(tmp_path)
    base, head = _notes_edit(root)

    other = _run(root, "check-range", "--notes", "v0.3.0", base, head)
    bogus = _run(root, "check-range", "--notes", "main", base, head)

    assert other.returncode == 1
    assert bogus.returncode == 1
    assert "not a release tag" in bogus.stderr


def test_shared_check_notes_mode_refuses_a_deleted_notes_file(tmp_path: Path) -> None:
    """In notes mode, deleting the tag's notes file is refused."""
    root = _release_repo(tmp_path)
    _, base = _bump(root, "kmctl", "0.2.0")
    _git(root, "rm", "-q", ".github/release-notes/v0.2.0.md")
    head = _commit(root, "drop the notes")

    res = _run(root, "check-range", "--notes", "v0.2.0", base, head)

    assert res.returncode == 1


def _status(
    context: str, state: str = "success", login: str = "github-actions[bot]"
) -> dict[str, Any]:
    """One commit status as GitHub's list-statuses endpoint returns it."""
    return {"context": context, "state": state, "creator": {"login": login}}


def _has_statuses(
    root: Path, statuses: list[dict[str, Any]]
) -> subprocess.CompletedProcess[str]:
    """Run ``has-statuses`` with ``statuses`` as JSON on stdin."""
    return subprocess.run(
        [sys.executable, str(SCRIPT), "has-statuses"],
        input=json.dumps(statuses),
        capture_output=True,
        text=True,
        check=False,
        cwd=root,
    )


REQUIRED = ["audit", "knowledge", "prek", "tests"]


def test_shared_check_has_statuses_passes_four_from_github_actions(
    tmp_path: Path,
) -> None:
    """The four required contexts, each newest a success from github-actions[bot], pass."""
    statuses = [_status(c) for c in REQUIRED] + [_status("audit", "pending")]

    res = _has_statuses(tmp_path, statuses)

    assert res.returncode == 0, res.stderr


@pytest.mark.parametrize(
    "statuses",
    [
        [_status(c) for c in REQUIRED[1:]],
        [_status("audit", "pending")] + [_status(c) for c in REQUIRED],
        [_status("audit", login="someone")] + [_status(c) for c in REQUIRED[1:]],
        [],
    ],
    ids=["missing", "newest-pending", "other-author", "none"],
)
def test_shared_check_has_statuses_refuses_anything_less(
    tmp_path: Path, statuses: list[dict[str, Any]]
) -> None:
    """A missing context, a newer pending one or one from another author is refused, naming the context."""
    res = _has_statuses(tmp_path, statuses)

    assert res.returncode == 1
    assert "audit" in res.stderr
