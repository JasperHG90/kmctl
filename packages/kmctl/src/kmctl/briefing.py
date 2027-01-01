"""The session briefing: where knowledge lives, which skill to use, and the reading rules (ADR 0002).

The SessionStart hook in kmctl's APM package relays it, so it is read
at the start of every session in every harness. It reads state and writes
nothing, and stays within ``TOKEN_BUDGET`` (invariant I3). The rules for
writing knowledge are not in it: kmctl's APM package installs them in each
harness's rules folder, which reaches the system prompt anyway. It carries only
``RULES``, the guidance those files do not.
"""

import json
import os
import re
from dataclasses import asdict, dataclass, field
from importlib.metadata import version
from pathlib import Path
from typing import Protocol
from urllib.parse import unquote, urlparse

import yaml
from pydantic import BaseModel, Field, ValidationError

from kmctl import plugin
from kmctl.docs_index import docs_unstarted
from kmctl.kinds import ARCHITECTURE

#: The most tokens the briefing may take, estimated at CHARS_PER_TOKEN.
TOKEN_BUDGET = 500
CHARS_PER_TOKEN = 4

#: Guidance the knowledge rules kmctl's package installs do not carry.
RULES = [
    (
        "due-is-a-lead",
        (
            "Treat a page kmctl's review_due tool lists (a source changed after the "
            "page's last commit, or its stale_after passed) as a lead to check, "
            "not a fact."
        ),
    ),
    (
        "superseded",
        "A deprecated record is replaced; use the one its top line names.",
    ),
]

ROUTING = """\
Knowledge in this repository:
- docs/: pages for people who use the project, one folder per Diataxis type.
- .okf/: an OKF v0.2 bundle for people and agents working on it. Start at
  .okf/summary.md. manifesto.md is the design; decisions/ records choices on how
  the team builds that no lint enforces; architecture/ the design as diagrams;
  practices/ lessons; proposals/ designs not yet built; prototypes/ spikes.
- Skills do repeatable tasks; the rules your tool loads cover writing knowledge.
Verbs: read with okf's MCP tools search_concepts, read_concept, get_neighbors;
find open drafts with kmctl's decisions tool; write with kmctl's tools new (a
draft decision unasked when a choice meets the bar; kind doc, a tutorial,
how-to, reference or explanation page, when a change alters what a user sees),
check when done (fix writes indexes; never edit one), mv, supersede; accept
asks the person; schema gives a kind's shape, candidates changes no decision
covers, review_due what is due. A decision number clash (CI's comment, or "Renumber this to NNNN"):
check with fix and base origin/BASE, or mv to the number the person names.
People run kmctl check --fix. Push drafts: the author accepts each on the pull
request or with kmctl accept N; never set status by hand."""

#: ROUTING for a bundle with no .okf/summary.md yet (kmctl init writes one).
ROUTING_NO_SUMMARY = ROUTING.replace(
    "Start at\n  .okf/summary.md.", "Start at\n  .okf/index.md."
)

EMPTY = "No .okf/ bundle here. Run kmctl init to start docs/ and .okf/."

_FIRST_SENTENCE = re.compile(r"\.\s| - ")
#: Words kept from a skill's description, so none can break TOKEN_BUDGET.
_SUMMARY_WORDS = 12


@dataclass(frozen=True)
class Setup:
    """Whether the repository's knowledge is set up, which the agent settles with the user first.

    Attributes
    ----------
    initialized : bool
        ``kmctl init`` has run: there is an ``.okf/`` folder.
    manifesto_written : bool
        ``.okf/manifesto.md`` has text under its headings, not only init's scaffold.
    architecture_detailed : bool
        ``.okf/architecture/`` has a page other than its index.
    docs_unstarted : bool
        The bundle has grown past what init writes and no Diataxis folder
        under docs/ holds a page (``docs_index.docs_unstarted``).
    """

    initialized: bool
    manifesto_written: bool
    architecture_detailed: bool
    docs_unstarted: bool = False


@dataclass(frozen=True)
class Briefing:
    """The parts of the briefing."""

    routing: str
    setup: Setup
    rules: list[tuple[str, str]]
    skills: list[tuple[str, str]]
    okf_missing: list[str] = field(default_factory=list)


def _skill_summary(skill_md: Path) -> str:
    """A SKILL.md's ``metadata.summary`` whole, else its description's first sentence cut at 12 words, else a pointer to the file.

    The Agent Skills format keeps keys of its own under ``metadata``, so a
    hand-written summary sits there, where every harness loads the skill.

    SKILL.md front matter is Claude Code's skill format, not an OKF concept, so
    it is parsed here rather than read through ``okf.front_matter`` (I4 covers OKF).
    """
    text = skill_md.read_text(encoding="utf-8") if skill_md.is_file() else ""
    end = text.find("\n---", 4)
    try:
        data = (
            yaml.safe_load(text[4:end])
            if text.startswith("---\n") and end != -1
            else None
        )
    except yaml.YAMLError:
        data = None
    metadata = data.get("metadata") if isinstance(data, dict) else None
    summary = metadata.get("summary") if isinstance(metadata, dict) else None
    if isinstance(summary, str) and summary.strip():
        return " ".join(summary.split())
    description = data.get("description") if isinstance(data, dict) else None
    if not isinstance(description, str) or not description.strip():
        return "see its SKILL.md."
    first = _FIRST_SENTENCE.split(description.strip(), maxsplit=1)[0].rstrip(".")
    clipped = _clip(first)
    return clipped if clipped.endswith("...") else clipped + "."


def _clip(text: str) -> str:
    """``text`` cut at _SUMMARY_WORDS words, ending in "..." when cut."""
    words = text.split()
    if len(words) > _SUMMARY_WORDS:
        return " ".join(words[:_SUMMARY_WORDS]).rstrip(",;:") + "..."
    return " ".join(words)


def load_skills() -> list[tuple[str, str]]:
    """Each skill folder kmctl's package ships, as (name, when to use it), read at run time."""
    folder = plugin.skills_dir()
    if not folder.is_dir():
        return []
    return [
        (p.name, _skill_summary(p / "SKILL.md"))
        for p in sorted(folder.iterdir())
        if p.is_dir()
    ]


def estimate_tokens(text: str) -> int:
    """About how many tokens ``text`` takes, at CHARS_PER_TOKEN characters each."""
    return -(-len(text) // CHARS_PER_TOKEN)


def _manifesto_written(manifesto: Path) -> bool:
    """Whether ``manifesto`` has a line of text that is not front matter, a heading or blank."""
    if not manifesto.is_file():
        return False
    text = manifesto.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        text = text[end + 4 :] if end != -1 else ""
    return any(
        line.strip() and not line.lstrip().startswith("#") for line in text.splitlines()
    )


def read_setup(root: Path) -> Setup:
    """Whether ``root`` has kmctl initialized, a written manifesto and an architecture page."""
    okf = root / ".okf"
    architecture = okf / ARCHITECTURE
    return Setup(
        initialized=okf.is_dir(),
        manifesto_written=_manifesto_written(okf / "manifesto.md"),
        architecture_detailed=architecture.is_dir()
        and any(p.name != "index.md" for p in architecture.glob("*.md")),
        docs_unstarted=docs_unstarted(root),
    )


def find_bundle(start: Path) -> Path | None:
    """The nearest folder with ``.okf/``, from ``start`` up, or None.

    It stops at the first folder holding ``.git`` (a folder, or a file in a
    worktree or submodule), as ``pin.find_lock`` does, so a repository cloned
    inside another is never briefed on the outer one.
    """
    folder = start.resolve()
    for candidate in (folder, *folder.parents):
        if (candidate / ".okf").is_dir():
            return candidate
        if (candidate / ".git").exists():
            return None
    return None


def build_briefing(start: Path, harness: str = "claude") -> Briefing:
    """Build the briefing for the repository ``start`` is in.

    Parameters
    ----------
    start : Path
        The repository, or a folder in it (``find_bundle``).
    harness : str
        The harness whose hook asks: ``claude`` or ``antigravity``. It picks
        where to look for okf's skills.

    Returns
    -------
    Briefing
        Routing (starting at .okf/summary.md, or at .okf/index.md when there
        is no summary; its first line gives the path to the repository when
        that is above ``start``), setup, RULES and
        the package's skills (empty when there is no .okf/), and okf's
        pieces missing from the install (``plugin.okf_missing``).
    """
    root = find_bundle(start) or start
    setup = read_setup(root)
    missing = plugin.okf_missing(root, harness)
    if not setup.initialized:
        return Briefing(
            routing=EMPTY,
            setup=setup,
            rules=RULES,
            skills=[],
            okf_missing=missing,
        )
    routing = (
        ROUTING if (root / ".okf" / "summary.md").is_file() else ROUTING_NO_SUMMARY
    )
    # Relative, because an absolute path does not fit TOKEN_BUDGET.
    above = Path(os.path.relpath(root, start.resolve())).as_posix()
    if above != ".":
        routing = routing.replace("in this repository:", f"in the repo at {above}:", 1)
    return Briefing(
        routing=routing,
        setup=setup,
        rules=RULES,
        skills=load_skills(),
        okf_missing=missing,
    )


def okf_line(missing: list[str]) -> str:
    """The briefing's line naming okf's missing pieces and the fix."""
    return (
        f"okf is missing here: {', '.join(missing)}. kmctl's package depends on it; "
        "ask the user to run apm install (apm install -g for a user-scope "
        "install), then kmctl doctor."
    )


#: Appended to the setup line while ``Setup.docs_unstarted``; softer than "Setup first", since not every project has users.
DOCS_NOTE = (
    "Docs: no page in docs/ yet; write one when a change alters what a user sees."
)


def setup_line(setup: Setup) -> str:
    """The briefing's setup line: all done, or what is missing and that it comes first, then the docs note when it applies."""
    line = _setup_state(setup)
    return f"{line} {DOCS_NOTE}" if setup.docs_unstarted else line


def _setup_state(setup: Setup) -> str:
    """The setup line without the docs note."""
    if not setup.initialized:
        return (
            "Setup first: kmctl is not initialized. Ask the user to run kmctl "
            "init, then write the manifesto and architecture with you."
        )
    missing = [
        text
        for done, text in (
            (setup.manifesto_written, "manifesto not written"),
            (setup.architecture_detailed, "no architecture pages"),
        )
        if not done
    ]
    if not missing:
        return "Setup: kmctl initialized, manifesto written, architecture detailed."
    return (
        f"Setup first: {'; '.join(missing)}. Ask the user to fill these in "
        "with you now."
    )


def render(briefing: Briefing) -> str:
    """The briefing as text for the session start."""
    lines = [
        f"kmctl briefing (kmctl {version('kmctl')})",
        setup_line(briefing.setup),
    ]
    if briefing.okf_missing:
        lines.append(okf_line(briefing.okf_missing))
    lines.append(briefing.routing)
    if briefing.skills:
        lines.append("kmctl skills:")
        lines += [f"- {name}: {summary}" for name, summary in briefing.skills]
    lines.append("Reading knowledge:")
    lines += [f"- {name}: {text}" for name, text in briefing.rules]
    return "\n".join(lines)


def as_dict(briefing: Briefing) -> dict:
    """The briefing as one JSON-ready object."""
    data = asdict(briefing)
    data["rules"] = [{"name": n, "text": t} for n, t in briefing.rules]
    data["skills"] = [{"name": n, "summary": s} for n, s in briefing.skills]
    return data


class _Stdin(Protocol):
    """What ``hook_workspace`` uses of standard input."""

    def isatty(self) -> bool:
        """Whether it is a terminal."""
        ...

    def read(self) -> str:
        """All of it."""
        ...


class _HookInput(BaseModel):
    """The JSON object Antigravity sends a hook on stdin, with the field kmctl reads."""

    workspace_paths: list[str] = Field(
        default_factory=list,
        alias="workspacePaths",
        description="The open workspaces' folders; the first is the repository.",
    )


def hook_workspace(stdin: _Stdin | None) -> Path | None:
    """The repository an Antigravity hook names on stdin, or None.

    Antigravity sends every hook a JSON object whose ``workspacePaths`` lists
    the open workspaces; the first is the repository. A terminal is never
    read, so a person running the command by hand is not left waiting. Empty
    input, input that is not that JSON, and a path that is not a folder all
    give None, and the caller falls back to ``--path``. A ``file://`` URI is
    read as its path.
    """
    if stdin is None or stdin.isatty():
        return None
    try:
        paths = _HookInput.model_validate_json(stdin.read()).workspace_paths
    except ValidationError:
        return None
    first = paths[0] if paths else ""
    if not first:
        return None
    if first.startswith("file://"):
        first = unquote(urlparse(first).path)
    path = Path(first)
    return path if path.is_dir() else None


def as_antigravity(text: str) -> str:
    """The briefing ``text`` in the JSON an Antigravity SessionStart hook prints to inject it."""
    return json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": text}}]})
