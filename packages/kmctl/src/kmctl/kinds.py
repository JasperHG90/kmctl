"""The document kinds kmctl knows, with their front matter and body sections, and their JSON Schema.

``KINDS`` is the one definition: the MCP ``new`` tool takes its skeletons
from it, ``kmctl init`` the manifesto's and the summary's sections, the
``supersede`` tool the deprecated status, and the ``schema`` tool returns a
schema built from it, so the schema is what kmctl writes. Field names come only from
``ALLOWED_FIELDS`` (invariant I4).
"""

from dataclasses import dataclass
from typing import Any

from kmctl.okf import ALLOWED_FIELDS

#: The OKF v0.2 status values (section 5.4).
DRAFT, STABLE, DEPRECATED = "draft", "stable", "deprecated"
STATUS_VALUES = (DRAFT, STABLE, DEPRECATED)

#: An architecture page's type, and the section every one ends with
#: (``packages/kmctl/apm/claude/.apm/instructions/diagrams-stay-current.instructions.md``).
ARCHITECTURE = "architecture"
DEPICTS = "Depicts"

#: The summary's sections, by what a reader needs rather than by concept
#: folder; the indexes list the concepts (ADR 0027).
SUMMARY_SECTIONS = [
    "The project",
    "How it works",
    "What it has settled",
    "Where it stands",
]

#: The heading the ``supersede`` tool appends to a record, before its date,
#: and the old form of a record's corrections.
CORRECTION = "Correction"
#: A decision's optional last sections, in this order: what it replaces, which
#: the supersede tool writes, and its dated corrections, one line per stale fact.
SUPERSEDES = "Supersedes"
CORRECTIONS = "Corrections"

#: The length caps ``kmctl check`` puts on a decision record a change adds
#: (check ``decision-length``): words in the body, then in ``description``,
#: a warning over either number, never an error. The first body cap is a
#: target to write toward, not a limit to fill.
BODY_CAPS = (500, 700)
DESCRIPTION_CAPS = (25, 40)

#: How a decision record reads, word for word as the okf-bundle rule and the
#: comment the ``new`` tool writes on a decision state it.
PLAIN_RULE = (
    "Write for a teammate who has a few minutes. Use short words and the "
    "active voice. Use a plain word where one works, not jargon. Do not hedge. "
    "Put one idea in each sentence."
)

#: How a decision states a requirement, word for word as the okf-bundle rule
#: and the comment under ## Decision state it.
KEY_WORDS_RULE = (
    "Write each requirement with an RFC 2119 key word in bold capitals: "
    "**MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT** or **MAY**. As RFC "
    "8174 says, the words carry that meaning only in capitals; use other "
    "words, such as can, where you mean no requirement."
)

#: The ### subsection of a decision's ## Context.
WHO = "Who this affects"
#: The ### subsections of a decision's ## Consequences, in order; the
#: section itself holds only them.
CONSEQUENCES = "Consequences"
CONSEQUENCE_PARTS = ["What becomes easier", "What becomes harder", "Risks we accept"]
#: Each section of a decision that has ### subsections, and those subsections.
SUBSECTIONS = {"Context": [WHO], CONSEQUENCES: CONSEQUENCE_PARTS}
#: The section a decision ends with before any ## Supersedes or ## Corrections.
REVISIT = "Revisit when"

#: The front matter field of a decision that lists the records, proposals
#: and prototypes it relates to (ADR 0083).
RELATED = "related"

#: The comments the ``new`` tool writes on a decision: one above the sections, then
#: one under each section and subsection. Words in comments do not count
#: toward the caps.
DECISION_GUIDE = {
    "": (
        f"{PLAIN_RULE} The title is the decision as a sentence. Aim for "
        f"{BODY_CAPS[0]} words in the body and keep it as short as the "
        f"decision allows; keep the description to {DESCRIPTION_CAPS[0]}. "
        f"kmctl check warns past those, and again past {BODY_CAPS[1]} and "
        f"{DESCRIPTION_CAPS[1]}. Put further detail in a linked prototype or "
        f"the pull request. List the ADRs, proposals and prototypes this record "
        f"relates to in the front matter's {RELATED}, one path from .okf/ "
        "each, such as /decisions/0012-slug.md."
    ),
    "Context": (
        "About 100 words with the subsection below: the problem and what "
        "forced a choice."
    ),
    WHO: "The people and teams who build, run or use what changes.",
    "Decision": (
        "About 150 words, in this order:\n"
        "- What we decided, in one or two sentences.\n"
        "- Why we decided it, in one or two sentences.\n"
        "- Why we prefer it over the alternatives, in one or two sentences, "
        "naming each rejected option.\n"
        f"Then each requirement as its own bullet. {KEY_WORDS_RULE}"
    ),
    CONSEQUENCES: "About 200 words across the three subsections, a few bullets each.",
    "What becomes easier": "What the team can now do, or do more simply.",
    "What becomes harder": "What now costs more effort, or can no longer be done.",
    "Risks we accept": "What could go wrong that the team takes on knowingly.",
    REVISIT: (
        "One to three bullets, about 50 words: what would make the team reopen this choice, "
        "such as a limit reached, a tool replaced or an assumption that "
        "stopped holding."
    ),
    SUPERSEDES: (
        f"When this record replaces another, the supersede tool adds a last "
        f"## {SUPERSEDES} section; do not write it by hand. Once the record is "
        f"accepted, a stale fact gets a dated line under ## {CORRECTIONS}: "
        "- YYYY-MM-DD: <fact>."
    ),
}


@dataclass(frozen=True)
class Last:
    """A body of free ``##`` sections whose last one is ``name``."""

    name: str


@dataclass(frozen=True)
class Pattern:
    """A body whose ``##`` headings each match the regular expression ``regex``."""

    regex: str
    meaning: str


#: A body: a fixed list of ``##`` sections in order, a heading pattern, free
#: sections with a fixed last one, or None for no fixed sections.
Body = list[str] | Pattern | Last | None


@dataclass(frozen=True)
class DocumentKind:
    """One kind of document: where it lives, its front matter and its body.

    Attributes
    ----------
    where : str
        The path it lives at, with placeholders such as ``SLUG``.
    purpose : str
        What it is for, in a few words, for the list.
    detail : str
        What only a rule says about it, for the schema's description.
    fields : tuple[str, ...]
        The top-level front matter fields it may carry, from ``ALLOWED_FIELDS``.
    required : tuple[str, ...]
        The fields kmctl always writes.
    type : str | None
        Its OKF ``type`` value, or None when it has no front matter type.
    status : str | None
        The ``status`` kmctl writes into a new one, or None for none.
    sections : Body
        Its body sections.
    then : Pattern | None
        Sections that may follow a fixed list, any number of them, or None.
    """

    where: str
    purpose: str
    detail: str
    fields: tuple[str, ...]
    required: tuple[str, ...]
    type: str | None
    status: str | None
    sections: Body
    then: Pattern | None = None


_CONCEPT = ("type", "title", "description", "tags", "generated", "status")
_REVIEWED = ("verified", "stale_after")
_WRITTEN = ("type", "title", "description", "tags", "generated")


def _concept(
    kind: str, where: str, purpose: str, detail: str, sections: list[str]
) -> DocumentKind:
    """A concept the ``new`` tool writes, which may name its sources."""
    return DocumentKind(
        where=where,
        purpose=purpose,
        detail=f"{detail} kmctl's new tool writes it (kind {kind}).",
        fields=(*_CONCEPT, *_REVIEWED, "sources"),
        required=_WRITTEN,
        type=kind,
        status=None,
        sections=sections,
    )


def _page(where: str, purpose: str, sections: Body) -> DocumentKind:
    """A file with no front matter."""
    return DocumentKind(
        where=where,
        purpose=purpose,
        detail="It has no front matter.",
        fields=(),
        required=(),
        type=None,
        status=None,
        sections=sections,
    )


#: The optional front matter of a docs/ page (ADR 0022).
_DOC_FIELDS = ("description", "stale_after", "verified", "sources")


def _doc_page(where: str, purpose: str, sections: Body) -> DocumentKind:
    """A docs/ page, whose front matter is optional and has no type."""
    return DocumentKind(
        where=where,
        purpose=purpose,
        detail=(
            "Its front matter is optional: kmctl's new tool (kind doc) writes "
            "description, stale_after three months ahead and an empty sources, "
            "never verified. The review_due tool lists it once stale_after passes or a "
            "source changes; it is not an OKF concept."
        ),
        fields=_DOC_FIELDS,
        required=(),
        type=None,
        status=None,
        sections=sections,
    )


KINDS: dict[str, DocumentKind] = {
    "decision": DocumentKind(
        where=".okf/decisions/NNNN-SLUG.md",
        purpose="one choice and why it was made",
        detail=(
            "The title is the decision as a sentence. Context says the "
            "problem and what forced a choice, with a ### Who this affects "
            "subsection. Decision says what was decided, why, and why over "
            "the alternatives, one or two sentences each, and writes each requirement with an RFC 2119 key "
            "word in bold capitals (**MUST**, **MUST NOT**, **SHOULD**, "
            "**SHOULD NOT**, **MAY**), read as RFC 8174 does. Consequences holds "
            f"three ### subsections: {', '.join(CONSEQUENCE_PARTS)}. "
            f"{REVISIT} holds one to three bullets on what would reopen the "
            f"choice. The front matter's {RELATED} lists the ADRs, proposals "
            "and prototypes it relates to, one path from .okf/ each with a "
            "leading /; kmctl check fails a path that does not exist. kmctl check warns when a record a change adds has a body "
            f"over {BODY_CAPS[0]} words, a target rather than a limit, or a "
            f"description over {DESCRIPTION_CAPS[0]}, and warns again over "
            f"{BODY_CAPS[1]} or {DESCRIPTION_CAPS[1]}; the body "
            f"counts until ## {SUPERSEDES} or ## {CORRECTIONS}, without HTML "
            "comments. An accepted record's existing text is never rewritten: "
            f"a stale fact gets a dated line under ## {CORRECTIONS}, one line "
            "per stale fact, and a changed decision gets a superseding record, "
            "for which kmctl's supersede tool sets status deprecated and adds "
            "'> Superseded by [ADR N](file) on YYYY-MM-DD.' under the old "
            "record's title. kmctl's "
            "new tool writes it, as status draft with draft=true until it is "
            "accepted."
        ),
        fields=(*_CONCEPT, *_REVIEWED, "sources", RELATED),
        required=(*_WRITTEN, "status"),
        type="decision",
        status=STABLE,
        sections=["Context", "Decision", CONSEQUENCES, REVISIT],
        then=Pattern(
            rf"{SUPERSEDES}|{CORRECTIONS}|{CORRECTION}, \d{{4}}-\d{{2}}-\d{{2}}",
            f"then, optionally, ## {SUPERSEDES} and ## {CORRECTIONS}, in that "
            f"order; ## {SUPERSEDES} lists the records this one replaces, or "
            "the part of one (- The <part> of [ADR N](file): <reason>.), and "
            f"the supersede tool writes it; ## {CORRECTIONS} holds one line per "
            "stale fact, - YYYY-MM-DD: <fact>.; an older record may instead "
            f"end in dated {CORRECTION}, YYYY-MM-DD sections, which still pass",
        ),
    ),
    "practice": _concept(
        "practice",
        ".okf/practices/SLUG.md",
        "a lesson backed by evidence",
        "The Evidence section points at what showed the lesson.",
        ["What happened", "The lesson", "Evidence"],
    ),
    "proposal": _concept(
        "proposal",
        ".okf/proposals/SLUG.md",
        "a design not yet built",
        "It stays a proposal until it is built or dropped.",
        ["Problem", "Proposal", "Open questions"],
    ),
    "prototype": _concept(
        "prototype",
        ".okf/prototypes/SLUG/README.md",
        "a spike, with its scripts beside it",
        "Its scripts live in the same folder as the README.",
        ["Question", "Method", "Results", "Conclusion"],
    ),
    "manifesto": DocumentKind(
        where=".okf/manifesto.md",
        purpose="what the project is for, its invariants and values",
        detail=(
            "Invariants carry ids such as I1 that other pages cite. The values "
            "are the operator's to write. kmctl init writes it with these "
            "sections, and the operator may change them."
        ),
        fields=(*_CONCEPT, *_REVIEWED),
        required=_WRITTEN,
        type="manifesto",
        status=None,
        sections=["What this is for", "Invariants", "Values"],
    ),
    "summary": DocumentKind(
        where=".okf/summary.md",
        purpose="the bundle's first page: what the knowledge says as a whole, citing its concepts",
        detail=(
            "There is one, and kmctl init writes it. Its body is at most 500 "
            "words, which kmctl check warns about (fails with --strict), and holds no counts or due "
            "lists. It is best-effort: the agent updates it when a change makes "
            "it wrong, and nothing checks that it is current (ADR 0069). It is "
            "never verified and has no stale_after."
        ),
        fields=(*_WRITTEN, "checked"),
        required=_WRITTEN,
        type="summary",
        status=None,
        sections=SUMMARY_SECTIONS,
    ),
    "index": DocumentKind(
        where=".okf/index.md",
        purpose="the bundle's root index, linking the summary, the manifesto and each section",
        detail=(
            "Its front matter carries only okf_version, and its body is a "
            "list of links, one per section. kmctl init writes it."
        ),
        fields=("okf_version",),
        required=("okf_version",),
        type=None,
        status=None,
        sections=None,
    ),
    "section-index": _page(
        ".okf/SECTION/index.md",
        "a section's index, one link per concept",
        None,
    ),
    "log": _page(
        ".okf/log.md",
        "a dated log of changes, kept by hand; kmctl writes none",
        Pattern(r"\d{4}-\d{2}-\d{2}", "one dated section per day, YYYY-MM-DD"),
    ),
    ARCHITECTURE: DocumentKind(
        where=".okf/architecture/SLUG.md",
        purpose="a diagram of the design, ending with what it depicts",
        detail=(
            f"Its sections are free except the last, {DEPICTS}, which lists the "
            "invariant ids, entry points and modules the diagram shows. No kmctl "
            "verb writes it."
        ),
        fields=(*_CONCEPT, *_REVIEWED, "sources"),
        required=("type", "title", "description"),
        type=ARCHITECTURE,
        status=None,
        sections=Last(DEPICTS),
    ),
    "tutorial": _doc_page(
        "docs/tutorials/SLUG.md",
        "a docs/ lesson that builds something",
        ["What you will build", "Before you start", "Steps", "What you learned"],
    ),
    "how-to": _doc_page(
        "docs/how-to/SLUG.md",
        "a docs/ page for one task",
        ["Before you start", "Steps", "Check it worked"],
    ),
    "reference": _doc_page(
        "docs/reference/SLUG.md",
        "a docs/ page of facts",
        ["Summary", "Details"],
    ),
    "explanation": _doc_page(
        "docs/explanation/SLUG.md",
        "a docs/ page on why",
        ["The question", "How it works", "Why it is this way"],
    ),
    "docs-index": _page(
        "docs/README.md",
        "the docs/ root index, written by hand: a link to each Diataxis folder's "
        "index and to any page outside those folders",
        None,
    ),
    "docs-folder-index": _page(
        "docs/FOLDER/README.md",
        "a Diataxis folder's index, one link per page, which kmctl check --fix "
        "generates from each page's title and description",
        None,
    ),
}

_DATE = {
    "anyOf": [
        {"type": "string", "format": "date-time"},
        {"type": "string", "format": "date"},
    ],
}
_BY_AT = {
    "type": "object",
    "additionalProperties": False,
    "required": ["by", "at"],
    "properties": {
        "by": {
            "type": "string",
            "description": "Who: process:NAME/VERSION for a tool, human:ID for a person.",
        },
        "at": {
            **_DATE,
            "description": (
                "When: a date (2026-10-15) or a UTC timestamp (2026-10-15T08:00:00Z)."
            ),
        },
    },
}

#: What each front matter field means, beside where ``ALLOWED_FIELDS`` says it comes from.
_FIELD_SCHEMAS: dict[str, dict[str, Any]] = {
    "okf_version": {"const": "0.2", "description": "The OKF version, quoted."},
    "type": {"type": "string", "description": "The kind of concept."},
    "title": {"type": "string", "description": "The title, as the page's # heading."},
    "description": {
        "type": "string",
        "description": "One sentence, the same as the index entry's.",
    },
    "tags": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Words to find it by; kmctl writes the kind.",
    },
    "generated": {**_BY_AT, "description": "Who wrote it and when."},
    "verified": {
        "anyOf": [{"type": "array", "items": _BY_AT}, _BY_AT],
        "description": (
            "Who accepted it and when, newest last: kmctl accept "
            "writes one on a decision. One mapping also reads as a list of one."
        ),
    },
    "sources": {
        "type": "array",
        "items": {
            "anyOf": [
                {"type": "string"},
                {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["resource"],
                    "properties": {
                        "id": {"type": "string", "description": "A short name."},
                        "resource": {
                            "type": "string",
                            "description": (
                                "A file or folder from the repository root, or "
                                "from .okf/ with a leading /."
                            ),
                        },
                    },
                },
            ]
        },
        "description": (
            "What it describes; the review_due tool lists it when one changes in a "
            "commit after its own last commit. The new tool writes sources as resource mappings."
        ),
    },
    "status": {
        "enum": list(STATUS_VALUES),
        "description": "How far to trust it.",
    },
    "related": {
        "type": "array",
        "items": {"type": "string", "pattern": "^/"},
        "description": (
            "The ADRs, proposals and prototypes a decision relates to, each a "
            "path from .okf/ with a leading /, such as /decisions/0012-slug.md; "
            "kmctl check fails one that does not exist, and the mv tool "
            "rewrites one it moves."
        ),
    },
    "stale_after": {
        **_DATE,
        "description": "When the review_due tool lists it as due.",
    },
    "checked": {
        "type": "object",
        "additionalProperties": False,
        "required": ["at", "against"],
        "properties": {
            "at": {
                **_DATE,
                "description": "When it was written, a UTC timestamp to the second.",
            },
            "against": {
                "type": "array",
                "items": {"type": "string"},
                "description": "The ids of the concepts the summary was checked against.",
            },
        },
        "description": (
            "An agent's word that the summary still held, which kmctl wrote "
            "before ADR 0048. Nothing reads it since ADR 0069; the mv tool still "
            "rewrites a renamed id in it so it names no dead id. A summary may "
            "drop it."
        ),
    },
}


def _sub_path(path: str, name: str) -> str:
    """The ``ALLOWED_FIELDS`` path of key ``name`` under ``path``.

    A path ending in ``[].`` is a list item's; ``verified`` written as one
    mapping has its keys under ``verified[].``, the way ``okf.field`` reads it.
    """
    if path.endswith("[]."):
        return f"{path}{name}"
    nested = f"{path}.{name}"
    return nested if nested in ALLOWED_FIELDS else f"{path}[].{name}"


def _cited(schema: dict[str, Any], path: str) -> dict[str, Any]:
    """``schema`` with each description at or under ``path`` ending in its OKF source."""
    out = dict(schema)
    if "description" in out:
        out["description"] = f"{out['description']} ({ALLOWED_FIELDS[path]})"
    if "properties" in out:
        out["properties"] = {
            name: _cited(sub, _sub_path(path, name))
            for name, sub in out["properties"].items()
        }
    if "items" in out:
        out["items"] = _cited(out["items"], f"{path}[].")
    if "anyOf" in out:
        out["anyOf"] = [_cited(alt, path) for alt in out["anyOf"]]
    return out


def _sections_json(body: Body) -> Any:
    """``body`` as the JSON value of ``x-kmctl-sections``."""
    if isinstance(body, Pattern):
        return {"pattern": body.regex}
    if isinstance(body, Last):
        return {"last": body.name}
    return body


def _body_text(body: Body, then: Pattern | None = None) -> str:
    """One sentence on ``body``, and the sections that may follow it, for the schema's description."""
    if isinstance(body, list):
        after = f", {then.meaning}" if then else ""
        return (
            "Body: these ## sections, in this order: " + ", ".join(body) + after + "."
        )
    if isinstance(body, Pattern):
        return f"Body: {body.meaning}."
    if isinstance(body, Last):
        return f"Body: any ## sections, the last one {body.name}."
    return "Body: no fixed ## sections."


def schema(name: str) -> dict[str, Any]:
    """The JSON Schema (draft 2020-12) of kind ``name``'s front matter, with its body in ``x-kmctl-sections`` and ``x-kmctl-then``.

    Raises
    ------
    KeyError
        When ``name`` is not in ``KINDS``.
    """
    kind = KINDS[name]
    properties = {}
    for f in kind.fields:
        sub = _cited(_FIELD_SCHEMAS[f], f)
        if f == "type" and kind.type is not None:
            sub = {**sub, "const": kind.type}
        properties[f] = sub
    out: dict[str, Any] = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": name,
        "description": f"{kind.where}: {kind.purpose}. {kind.detail} {_body_text(kind.sections, kind.then)}",
        "type": "object",
        "properties": properties,
        "required": list(kind.required),
        "additionalProperties": False,
        "x-kmctl-sections": _sections_json(kind.sections),
    }
    if kind.then is not None:
        out["x-kmctl-then"] = {"pattern": kind.then.regex}
    return out


def skeleton(name: str) -> list[str]:
    """The fixed ``##`` sections of kind ``name``, which kmctl writes as its skeleton.

    Raises
    ------
    TypeError
        When the kind's body is not a fixed list of sections.
    """
    sections = KINDS[name].sections
    if not isinstance(sections, list):
        raise TypeError(f"kind {name!r} has no fixed list of sections")
    return sections
