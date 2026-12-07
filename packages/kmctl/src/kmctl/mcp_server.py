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
from kmctl.accept import gh_person, needs_accept, unfilled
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
from kmctl.kinds import DRAFT, KINDS, STABLE, STATUS_VALUES
from kmctl.kinds import schema as kind_schema
from kmctl.mv import fix_decision_numbers
from kmctl.mv import mv as move_concept
from kmctl.okf import BadFrontMatter, field, split_front_matter
from kmctl.review_due import review_due as list_due
from kmctl.supersede import _number, _record, fix_superseded
from kmctl.supersede import supersede as supersede_decision
from kmctl.verified import _PERSON


def no_dialog_routes(number: str) -> str:
    """What an agent does when no dialog can accept decision ``number``, as one clause.

    Once the person has said accept in chat, the agent runs ``kmctl accept``,
    which names them by their gh login; otherwise the person commits the
    suggestion kmctl's CI action posts.
    """
    return (
        f"ask the person; only once they say accept in chat, run kmctl accept "
        f"{number} yourself (it names them by their gh login; add --by human:<id> "
        "if that is not theirs). Otherwise push: they commit the suggestion "
        "kmctl's CI action posts on the pull request"
    )


INSTRUCTIONS = f"""\
kmctl writes and checks a repository's knowledge: .okf/ concepts and docs/ \
pages. Every tool takes path, the repository: absolute, or relative to the \
folder the server started in, walking up to the first folder with .git; an \
absolute path is safest. To search and read knowledge, use okf's MCP server \
(search_concepts, read_concept, get_neighbors); this one does not.

Write with new (any concept kind, or a docs/ page when a change alters what a \
user sees), supersede, mv and check \
(fix=true writes the indexes, and with base renumbers a decision whose \
number the base took; never edit an index by hand). decisions lists the \
decision records, and with status=draft the open ones and how to accept \
each. new writes a decision as a draft: push it and open the pull request; \
CI fails only once the pull request is ready for review with a draft it \
adds still in it, and kmctl's CI action posts a suggestion its author \
commits to accept it. Never set status by hand. candidates lists the changes since the newest decision that may hold \
one no record covers. review_due lists pages due for review, and schema a \
document kind's shape.

A decision number clash, reported by check or by a pull request comment from \
kmctl's CI action, or a person asking "Renumber this to NNNN": run check with \
fix and base (origin/ and the branch this one merges into, such as \
origin/main), which moves the record to the next free number, or mv to the \
number the person names when it differs.

Only a person accepts a decision. The accept tool asks them in a dialog and \
writes only when they press Accept. A client that cannot show one gets a \
refusal, and a cancelled dialog writes nothing; then {no_dialog_routes("N")} \
(N is the decision's number). Never accept a decision the person did not \
say yes to. A refused call is a \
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
        Literal["decision", "practice", "proposal", "prototype", "doc"],
        Field(
            description="decision, practice, proposal or prototype for a .okf/ concept; doc for a docs/ page."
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
                "Not for docs: files or folders the concept describes, each of "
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
                "(30d, 12w, 6m, 1y) or a date (2027-01-15). Default: none."
            )
        ),
    ] = None,
    draft: Annotated[
        bool | None,
        Field(
            description=(
                "decision only. Default: a decision is written with status draft, "
                "since only a person accepts it; push it, and its author accepts it "
                "on the pull request. false writes it stable, only for a decision "
                "its author has already accepted. Leave it out for any other kind."
            )
        ),
    ] = None,
) -> CallToolResult:
    """Create a .okf/ concept or a docs/ page with its front matter, skeleton and index entry.

    Returns JSON: for a concept id, path and created_section; for a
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
            "a draft argument": draft is not None,
        }
        extra = [name for name, set_ in given.items() if set_]
        if extra:
            raise ToolError(
                f"refused: {', '.join(extra)} is not for a doc; leave it out"
            )
        return await _run(lambda: asdict(new_doc(root, doc_type, title, description)))
    if doc_type is not None:
        raise ToolError("refused: doc_type is for kind doc only; leave it out")
    return await _run(
        lambda: asdict(
            new_concept(
                root,
                kind,
                title,
                description,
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
            "show the person a dialog, and only a person accepts a decision; "
            f"{no_dialog_routes(short)}"
        )
    root = repo_root(path)
    rel, meta, body = await anyio.to_thread.run_sync(lambda: _record_text(root, number))
    status = field(meta, "status")
    if not needs_accept(meta):
        raise ToolError(
            f"refused: {rel} has status {status or 'none'} and a verified entry "
            "naming a person already, so it is accepted; nothing to do"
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
    becomes = (
        f"sets its status to {STABLE} and records you"
        if status == DRAFT
        else f"keeps its status, {status or 'none'}, and records you"
    )
    message = (
        f'Accept {title}? It says: "{quoted}" Accept {becomes} in its '
        f"verified entry ({rel}). Decline or "
        "cancel writes nothing."
    )
    return Elicit(message, form)


@server.tool()
async def accept(
    number: Number,
    answer: Annotated[ElicitationResult[BaseModel], Resolve(_ask)],
    path: RepoPath = ".",
) -> CallToolResult:
    """Ask the person, in a dialog, to accept a decision; it is written only when they press Accept.

    The person, not the agent, answers. Accept adds a verified entry naming
    them, sets a draft's status to stable and removes every HTML comment
    outside code, such as the writing tips new leaves; a record written stable with
    no person named is accepted the same way and keeps its status. Decline
    or cancel writes nothing. A client that cannot show a dialog is refused:
    then, only once the person says accept in chat, run kmctl accept N; or
    they commit the suggestion kmctl's CI action posts on the pull request.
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
            "status": done["status"],
            "verified": {"by": done["by"], "at": done["at"]},
            "message": (
                f"Wrote {done['path']}: status {done['status']} and a verified entry by "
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
                "deprecated) and description, and gets '> The <part> is superseded "
                "by [ADR NEW](file) on YYYY-MM-DD.' under its title, with no index "
                "marker"
            )
        ),
    ] = None,
    path: RepoPath = ".",
) -> CallToolResult:
    """Mark one decision superseded by another and link the two records both ways.

    The old record gets status deprecated, '> Superseded by [ADR NEW](file)
    on YYYY-MM-DD.' directly under its # title, and a description starting
    'Superseded by ADR NEW.'; no body line changes, and its index entry moves
    under ## Superseded. The new one gets a ## Supersedes bullet with the
    reason. With part, only that part is replaced: the old record keeps its
    status and description and gets '> The <part> is superseded by ...'
    under its title. Returns old and new, both concept ids.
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

    A decision's related front matter entry that points at the concept
    follows it too. Returns old, new, path, updated and mentions: lines that still name the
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
            description="First give each deprecated decision that names its replacement only at its end the superseded-by line under its title and the 'Superseded by ADR N.' description prefix, then write each docs/ folder README.md and .okf/ section index.md that is missing or out of date (decisions/index.md lists deprecated records under ## Superseded); with base, first move each decision this branch added whose number base took to the next number free on both sides."
        ),
    ] = False,
    no_drafts: Annotated[
        bool,
        Field(
            description=(
                "Also fail on each draft decision, and on each record the change "
                "adds whose verified names no person (check unaccepted); with "
                "base, only on those the branch adds. A pushed draft passes "
                "until then: CI sets it once the pull request is ready for review."
            )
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

    Returns fixed (the files fix wrote), mentions (with fix and base, each
    line a renumber left saying a moved record's old number or name, as
    file, line and text, to change by hand where it means that record) and
    findings, the list kmctl check --json prints (check, file, line,
    message, level). The change is done when no finding has level error.
    """
    root = repo_root(path)

    def work() -> dict[str, Any]:
        fixed: list[str] = []
        mentions: list[dict[str, Any]] = []
        if fix:
            if base is not None:
                renumbered = fix_decision_numbers(root, base)
                fixed += renumbered.changed
                mentions = [asdict(m) for m in renumbered.mentions]
            for created, updated in (
                fix_folder_indexes(root),
                fix_superseded(root),
                fix_okf_indexes(root),
            ):
                fixed += [rel for rel in created + updated if rel not in fixed]
        findings = run_checks(root, no_drafts=no_drafts, base=base)
        return {
            "fixed": fixed,
            "mentions": mentions,
            "findings": [asdict(f) for f in findings],
        }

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
    stale_after passed. A deprecated concept, such as a superseded
    decision, is never listed. Treat each as a lead to check, not a fact.
    """
    root = repo_root(path)
    return await _run(lambda: asdict(list_due(root, base=base)))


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
