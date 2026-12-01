"""``kmctl mcp``: kmctl's verbs as the tools of a stdio MCP server (ADR 0074).

Any harness that speaks MCP (Claude Code, Antigravity) starts ``kmctl mcp``
and calls these tools. Each wraps a library function (``accept`` and
``check`` the same ones their CLI verbs call, so both write the same bytes)
and returns that function's result as JSON. Each takes ``path``, the repository: a relative path resolves from
the folder the harness starts the server in, walking up to the first folder
with ``.git``. A refusal is a tool error, ``Error executing tool TOOL:
refused: REASON``, naming the fix.

``accept`` asks the person through MCP elicitation, so an agent cannot
accept a decision on its own. It asks through a ``Resolve``/``Elicit``
resolver, because ``ctx.elicit()`` fails on MCP 2026-07-28
(prototype mcp-elicitation), and writes only when the answer is ``accept``.

stdin and stdout carry the MCP messages, so the verbs run in a worker
thread and every subprocess they start gets ``stdin=DEVNULL``. Reading and
searching knowledge is okf's server's job (``search_concepts``,
``read_concept``, ``get_neighbors``); this one duplicates none of it.
"""

import json
import os
from collections.abc import Callable
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Any, Literal

import anyio.to_thread
from mcp.server.mcpserver import (
    Context,
    Elicit,
    ElicitationResult,
    MCPServer,
    Resolve,
)
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, TextContent
from pydantic import BaseModel, Field, create_model

from kmctl.accept import accept as accept_decision
from kmctl.accept import gh_person, unfilled
from kmctl.candidates import candidates as list_candidates
from kmctl.checks import fix_okf_indexes, run_checks
from kmctl.concepts import ConceptError, new_concept
from kmctl.decisions import (
    decision_sentence,
    list_decisions,
    short_number,
)
from kmctl.docs import new_doc
from kmctl.docs_index import fix_folder_indexes
from kmctl.handoffs import live_handoffs
from kmctl.kinds import DRAFT, KINDS, STABLE, STATUS_VALUES
from kmctl.kinds import schema as kind_schema
from kmctl.mv import mv as move_concept
from kmctl.okf import BadFrontMatter, field, split_front_matter
from kmctl.review_due import review_due as list_due
from kmctl.supersede import _number, _record
from kmctl.supersede import supersede as supersede_decision
from kmctl.verified import _PERSON

#: The variable Claude Code sets to the session's id in a stdio server's environment.
SESSION_ID = "CLAUDE_CODE_SESSION_ID"


def no_dialog_routes(number: str) -> str:
    """The two ways a person accepts decision ``number`` without a dialog, as one sentence."""
    return (
        f"run kmctl accept {number} in a terminal, or commit the "
        "suggestion kmctl's CI action posts on the pull request"
    )


INSTRUCTIONS = f"""\
kmctl writes and checks a repository's knowledge: .okf/ concepts and docs/ \
pages. Every tool takes path, the repository: absolute, or relative to the \
folder the server started in, walking up to the first folder with .git; an \
absolute path is safest. To search and read knowledge, use okf's MCP server \
(search_concepts, read_concept, get_neighbors); this one does not.

Write with new (any concept kind, or a docs/ page), supersede, mv and check \
(fix=true writes the indexes; never edit one by hand). decisions lists the \
decision records, and with status=draft the open ones and how to accept \
each. candidates lists the changes since the newest decision that may hold \
one no record covers. review_due lists pages due for review, handoffs the \
live handoffs, and schema a document kind's shape.

Only a person accepts a decision. The accept tool asks them in a dialog and \
writes only when they press Accept. A client that cannot show one gets a \
refusal; then tell the person to {no_dialog_routes("N")} (N is the \
decision's number). Never accept for them another way. A refused call is a \
tool error that names the fix."""

server = MCPServer(
    name="kmctl",
    instructions=INSTRUCTIONS,
    version=version("kmctl"),
    log_level="WARNING",
)

RepoPath = Annotated[
    str,
    Field(
        description=(
            "The repository: absolute, or relative to the folder the server started "
            "in; kmctl walks up to the first folder with .git. Default: the folder "
            "the server started in."
        )
    ),
]
Number = Annotated[
    str,
    Field(
        description="A decision's number, as in its file name (0012-...) or without the zeros (12)."
    ),
]


def repo_root(path: str) -> Path:
    """The repository ``path`` names: it, or the nearest folder above it with ``.git``.

    Raises
    ------
    ToolError
        When ``path`` is not a folder.
    """
    start = Path(path).expanduser()
    start = start if start.is_absolute() else Path.cwd() / start
    if not start.is_dir():
        raise ToolError(
            f"refused: {path} is not a folder; give the repository's absolute path"
        )
    start = start.resolve()
    for folder in (start, *start.parents):
        if (folder / ".git").exists():
            return folder
    return start


def _json(value: Any) -> CallToolResult:
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(value))])


async def _run(work: Callable[[], Any]) -> CallToolResult:
    """Run ``work`` in a worker thread and return its value as JSON, or refuse the call.

    Raises
    ------
    ToolError
        With ``refused: REASON`` when the library refuses the call; the SDK
        puts the tool's name in front.
    """
    try:
        value = await anyio.to_thread.run_sync(work)
    except (ConceptError, ValueError) as error:
        raise ToolError(f"refused: {error}") from error
    return _json(value)


@server.tool()
async def new(
    kind: Annotated[
        Literal["decision", "practice", "proposal", "prototype", "handoff", "doc"],
        Field(
            description="decision, practice, proposal, prototype or handoff for a .okf/ concept; doc for a docs/ page."
        ),
    ],
    title: Annotated[
        str, Field(description="The title; its kebab-case form names the file.")
    ],
    description: Annotated[
        str,
        Field(
            description="One sentence for the front matter and the index entry. Required for a concept; optional for a doc."
        ),
    ] = "",
    path: RepoPath = ".",
    doc_type: Annotated[
        Literal["tutorial", "how-to", "reference", "explanation"] | None,
        Field(
            description="doc only, and required for it: the Diataxis type (a lesson, one task, facts, or why)."
        ),
    ] = None,
    sources: Annotated[
        list[str] | None,
        Field(
            description=(
                "Not for handoffs or docs: files or folders the concept describes, each of "
                "which must exist (from the repository root, from the concept's folder, or "
                "from .okf/ with a leading /). review_due lists the concept once a later "
                "commit changes one."
            )
        ),
    ] = None,
    stale_after: Annotated[
        str | None,
        Field(
            description=(
                "Not for docs: when review_due lists the concept, as a duration from now "
                "(30d, 12w, 6m, 1y) or a date (2027-01-15). Default: 14d for a handoff, none "
                "for the rest."
            )
        ),
    ] = None,
    draft: Annotated[
        bool,
        Field(
            description="decision only: write status draft, for a choice not yet accepted; only a person accepts it."
        ),
    ] = False,
    key: Annotated[
        str | None,
        Field(
            description=(
                "handoff only: a session key; a handoff with the same key is updated in "
                "place. Leave it out in Claude Code, where the server reads the session id "
                f"({SESSION_ID}) itself. Pass a key only to tie the handoff to another "
                "session. In Antigravity, which sets no session id, leave it out: each "
                "handoff is then a new file. An empty key is refused."
            )
        ),
    ] = None,
) -> CallToolResult:
    """Create a .okf/ concept or a docs/ page with its front matter, skeleton and index entry.

    Returns JSON: for a concept id, path, created_section and updated; for a
    doc path, created_folder and warnings.
    Then write the sections it made and run check.
    """
    root = repo_root(path)
    if kind == "doc":
        if doc_type is None:
            raise ToolError(
                "refused: a doc needs doc_type: tutorial, how-to, reference or explanation"
            )
        given = {
            "sources": sources is not None,
            "stale_after": stale_after is not None,
            "key": key is not None,
            "draft=true": draft,
        }
        extra = [name for name, set_ in given.items() if set_]
        if extra:
            raise ToolError(
                f"refused: {', '.join(extra)} is not for a doc; leave it out"
            )
        return await _run(lambda: asdict(new_doc(root, doc_type, title, description)))
    if doc_type is not None:
        raise ToolError("refused: doc_type is for kind doc only; leave it out")
    if kind == "handoff" and key is None:
        key = os.environ.get(SESSION_ID) or None
    return await _run(
        lambda: asdict(
            new_concept(
                root,
                kind,
                title,
                description,
                key=key,
                stale_after=stale_after,
                sources=sources,
                draft=draft,
            )
        )
    )


def _record_text(root: Path, number: str) -> tuple[str, dict[str, Any], str]:
    """Decision ``number``'s repository-relative path, front matter and body.

    Raises
    ------
    ToolError
        When the record is missing or unreadable.
    """
    try:
        path = _record(root / ".okf" / "decisions", _number(number))
        meta, body = split_front_matter(path.read_text(encoding="utf-8"))
    except ConceptError as error:
        raise ToolError(f"refused: {error}") from error
    except (BadFrontMatter, UnicodeDecodeError) as error:
        raise ToolError(f"refused: {error}; fix its front matter first") from error
    return path.relative_to(root).as_posix(), meta, body


def _identity_form() -> type[BaseModel]:
    """The dialog's one field: who accepts, filled in with ``human:`` and the gh login when gh gives one."""
    help_text = "Who accepts it, as human:<id>; written as the record's verified entry."
    person = gh_person()
    # The pattern tells a client what to accept; the tool checks it again,
    # so a client that ignores it gets the dialog's own refusal.
    extra = {"pattern": f"^{_PERSON.pattern}$"}
    spec = (
        Field(
            default=person,
            title="Accept as",
            description=help_text,
            json_schema_extra=extra,
        )
        if person
        else Field(title="Accept as", description=help_text, json_schema_extra=extra)
    )
    return create_model("AcceptDecision", by=(str, spec))


async def _ask(number: str, ctx: Context, path: str = ".") -> Elicit[BaseModel]:
    """Ask the person to accept draft decision ``number``, quoting its Decision sentence.

    Raises
    ------
    ToolError
        When the client declared no elicitation capability, so no person can
        answer, or the record is missing, not a draft or not filled in
        (``unfilled``), so no dialog shows.
    """
    short = short_number(number)
    caps = ctx.client_capabilities
    if caps is None or caps.elicitation is None:
        raise ToolError(
            "refused: this client declared no elicitation capability, so it cannot "
            f"ask the person, and only a person accepts a decision; tell them to "
            f"{no_dialog_routes(short)}"
        )
    root = repo_root(path)
    rel, meta, body = await anyio.to_thread.run_sync(lambda: _record_text(root, number))
    status = field(meta, "status")
    if status != DRAFT:
        raise ToolError(
            f"refused: {rel} has status {status or 'none'}, not {DRAFT}; only a draft is accepted"
        )
    missing = await anyio.to_thread.run_sync(
        lambda: unfilled((root / rel).read_text(encoding="utf-8"))
    )
    if missing:
        raise ToolError(
            f"refused: {rel} is not filled in: {'; '.join(missing)}. Fill it in, "
            "then call accept again"
        )
    quoted = decision_sentence(body) or str(field(meta, "description", "") or "")
    title = str(field(meta, "title", rel))
    form = await anyio.to_thread.run_sync(_identity_form)
    message = (
        f'Accept {title}? It says: "{quoted}" Accept sets its status to '
        f"{STABLE} and records you in its verified entry ({rel}). Decline or "
        "cancel writes nothing."
    )
    return Elicit(message, form)


@server.tool()
async def accept(
    number: Number,
    answer: Annotated[ElicitationResult[BaseModel], Resolve(_ask)],
    path: RepoPath = ".",
) -> CallToolResult:
    """Ask the person, in a dialog, to accept a draft decision; it is written only when they press Accept.

    The person, not the agent, answers. Accept sets status stable and adds a
    verified entry naming them; decline or cancel writes nothing. A client
    that cannot show a dialog is refused: then the person runs kmctl accept N
    in a terminal, or commits the suggestion kmctl's CI action posts
    on the pull request.
    """
    short = short_number(number)
    if answer.action == "decline":
        return _json(
            {
                "accepted": False,
                "action": "decline",
                "message": f"Nothing was written: the person declined decision {short}.",
            }
        )
    if answer.action == "cancel":
        return _json(
            {
                "accepted": False,
                "action": "cancel",
                "message": (
                    f"Nothing was written: the dialog for decision {short} was cancelled. "
                    "If no dialog showed, your client cannot show one: "
                    f"{no_dialog_routes(short)}."
                ),
            }
        )
    by = str(answer.data.model_dump().get("by", "")).strip()
    if not _PERSON.fullmatch(by):
        raise ToolError(
            f"refused: the identity must look like human:<your id>, such as "
            f"human:jasper, not {by!r}; nothing was written. Call accept again and "
            "type it that way"
        )
    root = repo_root(path)
    result = await _run(lambda: asdict(accept_decision(root, number, by)))
    done = json.loads(result.content[0].text)
    return _json(
        {
            "accepted": True,
            "action": "accept",
            "id": done["id"],
            "path": done["path"],
            "status": STABLE,
            "verified": {"by": done["by"], "at": done["at"]},
            "message": (
                f"Wrote {done['path']}: status {STABLE} and a verified entry by "
                f"{done['by']} at {done['at']}."
            ),
        }
    )


@server.tool()
async def supersede(
    old: Annotated[
        str, Field(description="The number of the decision being replaced.")
    ],
    new: Annotated[
        str,
        Field(
            description="The number of the decision that replaces it; write it first with new."
        ),
    ],
    reason: Annotated[
        str,
        Field(
            description=(
                "Why the new record replaces it, as one short clause; written as "
                "'- [ADR OLD](file): <reason>.' in the new record's ## Supersedes section."
            )
        ),
    ],
    part: Annotated[
        str | None,
        Field(
            description=(
                "When only part of the old decision is replaced, that part, such as "
                "'draft check'. The bullet then reads '- The <part> of [ADR OLD](file): "
                "<reason>.', and the old record keeps its status (it may already be "
                "deprecated) and gets '- YYYY-MM-DD: the <part> is superseded by "
                "[ADR NEW](file).' under ## Corrections, with no index marker"
            )
        ),
    ] = None,
    path: RepoPath = ".",
) -> CallToolResult:
    """Mark one decision superseded by another and link the two records both ways.

    The old record gets status deprecated and a dated 'superseded by' line
    under its ## Corrections; the new one gets a ## Supersedes bullet with
    the reason. With part, only that part is replaced: the old record keeps
    its status and gets a dated 'the <part> is superseded by' line. Returns
    old and new, both concept ids.
    """
    root = repo_root(path)
    return await _run(
        lambda: asdict(supersede_decision(root, old, new, reason, part=part))
    )


@server.tool()
async def mv(
    old: Annotated[
        str,
        Field(
            description="The concept's id: its path under .okf/ without .md, such as decisions/0008-x."
        ),
    ],
    new: Annotated[
        str,
        Field(description="Its new id, in the same folder, in kebab-case."),
    ],
    path: RepoPath = ".",
) -> CallToolResult:
    """Rename a concept in .okf/ and rewrite the links to it in .okf/ and docs/.

    Returns old, new, path, updated and mentions: lines that still name the
    old id, which you fix by hand.
    """
    root = repo_root(path)
    return await _run(lambda: asdict(move_concept(root, old, new)))


@server.tool()
async def check(
    path: RepoPath = ".",
    fix: Annotated[
        bool,
        Field(
            description="First write each docs/ folder README.md and .okf/ section index.md that is missing or out of date."
        ),
    ] = False,
    no_drafts: Annotated[
        bool,
        Field(
            description="Also fail on each draft decision; with base, only on those the branch adds."
        ),
    ] = False,
    base: Annotated[
        str | None,
        Field(
            description="The branch this one merges into, such as origin/main, for the checks that compare with it."
        ),
    ] = None,
) -> CallToolResult:
    """Check indexes, decision numbers and lengths, front matter and links, as kmctl check does.

    Returns fixed (the files fix wrote) and findings, the list kmctl check
    --json prints (check, file, line, message, level). The change is done
    when no finding has level error.
    """
    root = repo_root(path)

    def work() -> dict[str, Any]:
        fixed: list[str] = []
        if fix:
            for created, updated in (
                fix_folder_indexes(root),
                fix_okf_indexes(root),
            ):
                fixed += created + updated
        findings = run_checks(root, no_drafts=no_drafts, base=base)
        return {"fixed": fixed, "findings": [asdict(f) for f in findings]}

    return await _run(work)


@server.tool()
async def review_due(
    path: RepoPath = ".",
    base: Annotated[
        str | None,
        Field(
            description="List only what this branch made due since it split from this branch, such as origin/main."
        ),
    ] = None,
) -> CallToolResult:
    """List the .okf/ concepts and docs/ pages due for review, with the reasons.

    A page is due when a source changed after its own last commit or its
    stale_after passed. Treat each as a lead to check, not a fact.
    """
    root = repo_root(path)
    return await _run(lambda: asdict(list_due(root, base=base)))


@server.tool()
async def handoffs(path: RepoPath = ".") -> CallToolResult:
    """List the live handoffs in .okf/handoffs/, newest first: id, path, title, description and date."""
    root = repo_root(path)
    return await _run(lambda: [asdict(h) for h in live_handoffs(root)])


@server.tool()
async def schema(
    kind: Annotated[
        str | None,
        Field(
            description=f"One of: {', '.join(KINDS)}. Leave it out for the list of kinds."
        ),
    ] = None,
) -> CallToolResult:
    """The JSON Schema of one document kind's front matter and body, or the list of kinds and what each is for."""
    if kind is None:
        return _json({name: f"{k.where}, {k.purpose}" for name, k in KINDS.items()})
    if kind not in KINDS:
        raise ToolError(f"refused: no kind {kind!r}; give one of {', '.join(KINDS)}")
    return _json(kind_schema(kind))


@server.tool()
async def decisions(
    path: RepoPath = ".",
    status: Annotated[
        str | None,
        Field(
            description=f"Only records with this status, one of {', '.join(STATUS_VALUES)}; {DRAFT} lists the open ones."
        ),
    ] = None,
) -> CallToolResult:
    """List the decision records: number, id, path, title, status and description.

    For each draft, accept names the ways a person accepts it: this server's
    accept tool, kmctl accept N, or the suggestion on the pull request.
    """
    if status is not None and status not in STATUS_VALUES:
        raise ToolError(
            f"refused: no status {status!r}; give one of {', '.join(STATUS_VALUES)}"
        )
    root = repo_root(path)
    return await _run(lambda: [asdict(d) for d in list_decisions(root, status)])


@server.tool()
async def candidates(
    path: RepoPath = ".",
    since: Annotated[
        str | None,
        Field(
            description=(
                "List the changes after this commit, tag or branch, such as v0.13.0. "
                "Default: after the commit that added the newest committed decision "
                "record, or the whole history when there is none."
            )
        ),
    ] = None,
) -> CallToolResult:
    """List the changes since the newest decision record that may hold an unrecorded decision, highest score first.

    One change per ticket merge, pull request or plain commit: sha, parent,
    kind, subject, message, slug, plan, files, recorded (the decisions it
    added or amended), signals and score. It calls no model and writes
    nothing; the decision-gaps skill judges the list.
    """
    root = repo_root(path)
    return await _run(lambda: [asdict(c) for c in list_candidates(root, since)])


__all__ = ["INSTRUCTIONS", "no_dialog_routes", "server"]
