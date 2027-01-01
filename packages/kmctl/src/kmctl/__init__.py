"""kmctl: knowledge management for repositories that keep docs/ and an OKF bundle."""

import json
import sys
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Literal

import typer

from kmctl.accept import accept as accept_decision
from kmctl.accept import gh_person
from kmctl.briefing import (
    as_antigravity,
    as_dict,
    build_briefing,
    hook_workspace,
    render,
)
from kmctl.checks import fix_okf_indexes, run_checks
from kmctl.concepts import ConceptError
from kmctl.docs_index import fix_folder_indexes
from kmctl.doctor import as_json as doctor_json
from kmctl.doctor import render as render_doctor
from kmctl.doctor import run_doctor
from kmctl.mv import Mention, fix_decision_numbers
from kmctl.pin import add_notices, briefing_notices, hand_off
from kmctl.plugin import APM_CLI, Scope, package_installed
from kmctl.scaffold import AGENT_FILES, ScaffoldResult, scaffold
from kmctl.supersede import fix_superseded

app = typer.Typer(
    help="kmctl: keep a repository's docs/ and .okf/ knowledge current.",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)


def next_step(*steps: str) -> str:
    """The one ``Next:`` line a verb that writes files ends with; the last step is a kmctl verb."""
    return "Next: " + ", then ".join(steps)


def _print_version(value: bool) -> None:
    if value:
        typer.echo(f"kmctl {version('kmctl')}")
        raise typer.Exit()


@app.callback()
def _root(
    show_version: bool = typer.Option(
        False,
        "--version",
        "-V",
        callback=_print_version,
        is_eager=True,
        help=(
            "Print the kmctl version and exit, as kmctl X.Y.Z. In a project whose "
            "apm.lock.yaml pins another release, it prints the pinned version, "
            "followed by (pinned by apm.lock.yaml; kmctl X.Y.Z is on PATH). Set "
            "KMCTL_PINNED=1 for the bare line, as scripts need."
        ),
    ),
) -> None:
    """kmctl: keep a repository's docs/ and .okf/ knowledge current."""


_INIT_EPILOG = (
    "Examples:\n\n"
    "  kmctl init\n\n"
    "  kmctl init --path ../other-repo --json\n\n"
    "It writes docs/README.md; .okf/index.md, manifesto.md and "
    "summary.md (the bundle's first page, at most 500 words); a kmctl "
    "block (where knowledge lives and the agent's duties) in each CLAUDE.md and "
    "AGENTS.md; a new CLAUDE.md when there is none, holding only @AGENTS.md "
    "when AGENTS.md exists (Claude Code then reads AGENTS.md and its block "
    "once) and the block otherwise; and the first decision, Keep project "
    "knowledge in an OKF bundle, when .okf/decisions/ holds no decision record "
    "(no .md file but index.md, in it or a folder inside it); and a union merge "
    "for .okf/log.md and the .okf/ indexes in .gitattributes, so a local merge "
    "keeps the lines both branches added. It writes no .okf/log.md and never "
    "changes one people keep by hand (ADR 0066). It writes no "
    "rules: the knowledge rules come with kmctl's skills in its APM package, "
    "which apm install installs.\n\n"
    "A CLAUDE.md with an @AGENTS.md line, beside an AGENTS.md, gets no block. "
    "A CLAUDE.md or AGENTS.md symlink that is dangling or points outside the "
    "repository is left alone with a warning naming it and its target; when "
    "AGENTS.md is such a link and there is no CLAUDE.md, init writes no "
    "CLAUDE.md. A symlink inside the repository is written through.\n\n"
    "Run it again at any time: a "
    "file that already exists is kept, with these exceptions. The kmctl block "
    "between <!-- kmctl:start --> and <!-- kmctl:end --> is added or replaced, "
    "and no other text in the file changes. Writing the first decision into a "
    "kept bundle adds its index entry, and writing a manifesto or summary into "
    "one adds its entry to the kept .okf/index.md, so kmctl check passes after "
    "it. A kept .gitattributes gets "
    "only the union merge lines it lacks; a pattern it already gives a merge "
    "driver keeps that driver."
)


@app.command(epilog=_INIT_EPILOG)
def init(
    path: Annotated[
        Path,
        typer.Option(
            "--path",
            metavar="../other-repo",
            exists=True,
            file_okay=False,
            help="The repository to set up: an existing folder. Default: the current directory.",
        ),
    ] = Path("."),
    as_json: Annotated[
        bool,
        typer.Option(
            "--json",
            help=(
                "Print one JSON object with created, skipped, updated, warnings and "
                "linked (new pages it added to a kept .okf/index.md) lists, for scripts."
            ),
        ),
    ] = False,
) -> None:
    """Create docs/, a starter .okf/ bundle and a CLAUDE.md block; re-run to refresh the block."""
    _report_init(scaffold(path), as_json, package_installed(path))


def _report_init(result: ScaffoldResult, as_json: bool, installed: bool) -> None:
    """Print what init did: one JSON object, or a line per file.

    The Next: line starts with installing kmctl's package unless
    ``installed`` says it is already there.
    """
    if as_json:
        typer.echo(json.dumps(asdict(result)))
        return
    for rel in result.created:
        typer.echo(f"created {rel}")
    first = any(
        r.startswith(".okf/decisions/") and r != ".okf/decisions/index.md"
        for r in result.created
    )
    for rel in result.updated:
        if Path(rel).name in AGENT_FILES:
            why = "kmctl block"
        elif rel.startswith("docs/"):
            why = "generated index"
        elif rel == ".gitattributes":
            why = "union merge for the OKF log and indexes"
        elif rel == ".okf/index.md" and result.linked:
            names = " and ".join(Path(p).stem for p in result.linked)
            why = f"entry for the new {names}"
            if first:
                why += " and the first decision's"
        else:
            why = "first decision's entry"
        typer.echo(f"updated {rel} ({why})")
    for rel in result.linked:
        typer.echo(f"linked   {rel} from .okf/index.md")
    for rel in result.skipped:
        typer.echo(f"kept    {rel} (already there)")
    for warning in result.warnings:
        typer.echo(f"warning: {warning}", err=True)
    if result.created or result.updated:
        install = (
            []
            if installed
            else [
                (
                    "install kmctl's package with APM for the skills, the knowledge "
                    "rules and kmctl's MCP server (the kmctl README's install "
                    "section: an apm.yml entry, then apm install)"
                )
            ]
        )
        typer.echo(
            next_step(
                *install,
                "fill the purpose and invariants in .okf/manifesto.md (its values "
                "are the operator's to write)",
                "add a diagram page to .okf/architecture/ once there is code",
                "write a first page in docs/ with the new tool (kind doc) once the "
                "project has something a user can run, call or configure",
                "record a choice that changes how the team builds with the new tool "
                "of kmctl's MCP server",
            )
        )
    else:
        typer.echo("Nothing to do: every file already exists.")


def _echo_left(mentions: list[Mention], as_json: bool) -> None:
    """Print each line a renumber left saying the old number, as ``left  FILE:LINE  TEXT``, then what to do."""
    for m in mentions:
        typer.echo(f"left  {m.file}:{m.line}  {m.text}", err=as_json)
    if mentions:
        typer.echo(
            "These lines still say a moved record's old number or name, which kmctl "
            "cannot rewrite; change each one that means the moved record.",
            err=as_json,
        )


@app.command(
    epilog=(
        "Examples:\n\n"
        "  kmctl check\n\n"
        "  kmctl check --fix\n\n"
        "  kmctl check --path ../other-repo --json\n\n"
        "  kmctl check --strict\n\n"
        "  kmctl check --no-drafts\n\n"
        "  kmctl check --base origin/main\n\n"
        "  kmctl check --fix --base origin/main\n\n"
        "  kmctl check --no-drafts --base origin/main\n\n"
        "--fix rebuilds each .okf/ section index.md from the concepts in its "
        "folder, one entry per concept as kmctl's new tool writes it, so an index left "
        "with merge conflict lines is fixed by running it again. "
        ".okf/decisions/index.md lists deprecated records last, under "
        "## Superseded. First, a deprecated decision that names its replacement "
        "only at its end gets '> Superseded by [ADR N](file) on YYYY-MM-DD.' "
        "under its title and a description starting 'Superseded by ADR N.'; "
        "no line of its body changes.\n\n"
        "Two decision records with one number (two branches that both wrote a "
        "decision) fail, naming the call to kmctl's mv tool that moves one to the "
        "next free number. --base names which one: the record the base lacks, "
        "and --fix --base makes that move. A clash --base cannot pin on one "
        "record, such as two records new on the branch, is left to you.\n\n"
        "With --no-drafts and --base, only the draft decisions this branch adds "
        "fail: a draft already in .okf/decisions/ where the branch split from the "
        "base never does, even when the branch edits it. A record the branch "
        "adds with another status but no verified entry naming a person fails "
        "too (check unaccepted): nobody accepted it, so never set status by "
        "hand. Pushing a draft is fine: kmctl's CI action fails only once the "
        "pull request is ready for review, and posts a suggestion the author "
        "commits to accept each one.\n\n"
        "A decision record a change adds warns over 500 body words, a target "
        "rather than a limit, or a 25-word description, and again over 700 "
        "or 40; like any warning, it fails "
        "only with --strict (check decision-length). The body "
        "counts up to ## Supersedes or ## Corrections, without HTML comments. A "
        "record is new when the branch added it since it split from --base, or, "
        "without --base, when it is untracked or added since HEAD; an edit to an "
        "existing record is never checked.\n\n"
        "Exit 0 when nothing fails, 1 when a check fails, 2 when git finds no "
        "--base commit, or no commit where HEAD split from it "
        "(fetch full history), or when --fix --base cannot move a record, "
        "such as one whose file name is not kebab-case. A warning (such as "
        "docs/README.md not linking a docs/ folder, or a summary over 500 words) "
        "is printed but does not fail, unless --strict is given. "
        "A missing docs/ or .okf/ is reported as skipped, not failed. The "
        "kmctl-check pre-commit hook runs this command."
    ),
)
def check(
    path: Annotated[
        Path,
        typer.Option(
            "--path",
            metavar="../other-repo",
            exists=True,
            file_okay=False,
            help="The repository to check: an existing folder. Default: the current directory.",
        ),
    ] = Path("."),
    as_json: Annotated[
        bool,
        typer.Option(
            "--json",
            help=(
                "Print a JSON list of findings (check, file, line, message, level: "
                "error, warning or skipped), for scripts."
            ),
        ),
    ] = False,
    fix: Annotated[
        bool,
        typer.Option(
            "--fix",
            help=(
                "First mark each deprecated decision that names its replacement "
                "only at its end (a superseded-by line under its title, a "
                "'Superseded by ADR N.' description prefix), write each docs/ "
                "folder README.md index kmctl generates and each .okf/ section "
                "index.md that is missing or out of date, then check. With --base, first move each decision record this branch "
                "added whose number the base took, as kmctl's mv tool does, to the "
                "next number free on both sides, rewriting its title and every "
                "link to it. Without --base, it changes no other file."
            ),
        ),
    ] = False,
    strict: Annotated[
        bool,
        typer.Option(
            "--strict",
            help=(
                "Fail (exit 1) on warnings too, such as a summary over 500 words. "
                "Default: off, so warnings print and pass."
            ),
        ),
    ] = False,
    no_drafts: Annotated[
        bool,
        typer.Option(
            "--no-drafts",
            help=(
                "Also fail on, and list, each decision record whose status is draft, "
                "and each one the change adds with no verified entry naming a "
                "person; with --base, only those this branch adds. kmctl's CI action "
                "sets it on pull requests that are ready for review, with --base "
                "(ADR 0072), so a pushed draft passes until then. Default: off, so "
                "drafts pass."
            ),
        ),
    ] = False,
    base: Annotated[
        str | None,
        typer.Option(
            "--base",
            metavar="origin/main",
            help=(
                "The branch or commit this branch merges into. A decision whose "
                "number the branch added since it split from it fails when it "
                "gives that number to another file (a rename that keeps the "
                "number is fine), and the finding names the mv tool call that moves the record "
                "to the next number free on both sides. A changed line of a "
                "decision that was stable where the branch split is a warning "
                "(check rewrite) naming the fix: a dated line under ## Corrections, "
                "one line per stale fact, or a superseding record. A decision "
                "record is held to the length caps only when the branch added its "
                "file. With "
                "--no-drafts, a draft fails only when the branch added its file. "
                "kmctl's CI "
                "action passes origin/ and the pull request's base branch. "
                "Default: none, so only numbers clashing in this tree fail, and "
                "a decision record is new when it is untracked or added since HEAD."
            ),
        ),
    ] = None,
) -> None:
    """Check indexes agree with their folders, decision numbers and lengths, docs front matter, prototype READMEs and links."""
    fixed: list[str] = []
    left: list[Mention] = []
    try:
        if fix:
            if base is not None:
                renumbered = fix_decision_numbers(path, base)
                fixed += renumbered.changed
                left = renumbered.mentions
            for created, updated in (
                fix_folder_indexes(path),
                fix_superseded(path),
                fix_okf_indexes(path),
            ):
                fixed += [rel for rel in created + updated if rel not in fixed]
            for rel in fixed:
                typer.echo(f"fixed {rel}", err=as_json)
            _echo_left(left, as_json)
        findings = run_checks(path, no_drafts=no_drafts, base=base)
    except (ValueError, ConceptError) as error:
        for rel in getattr(error, "changed", []):
            typer.echo(f"fixed {rel}", err=as_json)
        _echo_left(getattr(error, "mentions", []), as_json)
        typer.echo(f"kmctl check: refused: {error}", err=True)
        raise typer.Exit(2) from error
    errors = [f for f in findings if f.level == "error"]
    warnings = [f for f in findings if f.level == "warning"]
    if as_json:
        typer.echo(json.dumps([asdict(f) for f in findings]))
    else:
        for f in findings:
            where = f.file if f.line is None else f"{f.file}:{f.line}"
            typer.echo(f"{f.level}  {f.check}  {where}  {f.message}")
        summary = f"{len(errors)} failed" if errors else "all checks passed"
        if warnings:
            summary += f", {len(warnings)} warning{'s' if len(warnings) > 1 else ''}"
            if strict:
                summary += " (failing: --strict)"
        typer.echo(summary)
        if fixed:
            typer.echo(next_step(f"git add {' '.join(fixed)}", "kmctl check"))
    if errors or (strict and warnings):
        raise typer.Exit(1)


@app.command(
    epilog=(
        "Examples:\n\n"
        "  kmctl briefing\n\n"
        "  kmctl briefing --path ../other-repo --json\n\n"
        '  echo \'{"workspacePaths": ["/repo"]}\' | kmctl briefing --format '
        "antigravity\n\n"
        "It briefs on the nearest folder with .okf/: the one given, or one "
        "above it, stopping at the folder with .git. From a subfolder it says "
        "where the repository is, as in Knowledge in the repo at ../..:\n\n"
        "The SessionStart hook in kmctl's package prints this: Claude "
        "Code's runs kmctl briefing, Antigravity's runs kmctl briefing --format "
        "antigravity. With --format antigravity the repository is "
        "workspacePaths[0] of the JSON object on stdin, which Antigravity sends "
        "every hook; when stdin is a terminal, empty or not that JSON, it is "
        "--path. In a project whose apm.lock.yaml pins another kmctl, the kmctl "
        "on PATH runs the pinned one if uv has it cached, and otherwise says to "
        "run just install. It adds a line when a newer kmctl release is out than "
        "the pin, read from kmctl/latest-release in the user's cache folder, "
        "which a background git ls-remote refreshes once a day; "
        "KMCTL_NO_UPDATE_CHECK=1 turns that off. It writes nothing in the "
        "repository."
    ),
)
def briefing(
    path: Annotated[
        Path,
        typer.Option(
            "--path",
            metavar="../other-repo",
            exists=True,
            file_okay=False,
            help=(
                "The repository to brief on, or a folder in it: an existing "
                "folder. Default: the current directory."
            ),
        ),
    ] = Path("."),
    as_json: Annotated[
        bool,
        typer.Option(
            "--json",
            help=(
                "Print one JSON object (routing, setup, rules, skills, okf_missing), "
                "for scripts."
            ),
        ),
    ] = False,
    output_format: Annotated[
        Literal["text", "antigravity"],
        typer.Option(
            "--format",
            metavar="text",
            help=(
                "text (the briefing as text; the default) or antigravity (one "
                'JSON object, {"injectSteps": [{"systemMessage": {"systemMessage": '
                "TEXT}}]}, for Antigravity's SessionStart hook, with the "
                "repository read from the hook's stdin). Not with --json."
            ),
        ),
    ] = "text",
) -> None:
    """Print the session briefing: where knowledge lives, the skills, and the rules for reading knowledge."""
    if output_format == "antigravity":
        if as_json:
            raise typer.BadParameter(
                "--json prints the briefing's parts and --format antigravity the "
                "hook's JSON; give one of them",
                param_hint="'--format'",
            )
        root = hook_workspace(sys.stdin) or path
        out = as_antigravity(render(build_briefing(root, "antigravity")))
        typer.echo(add_notices(out, "antigravity", briefing_notices(root)))
        return
    result = build_briefing(path)
    out = json.dumps(as_dict(result)) if as_json else render(result)
    typer.echo(add_notices(out, "json" if as_json else "text", briefing_notices(path)))


@app.command(
    "accept",
    epilog=(
        "Examples:\n\n"
        "  kmctl accept 12\n\n"
        "  kmctl accept 0012 --by human:jasper --json\n\n"
        "It adds a verified entry naming the person and the UTC time (by: "
        "human:<id>, at), sets a draft's status to stable, keeps any other "
        "status, and removes every HTML comment outside code, such as the "
        "writing tips the new tool leaves; no other line changes. It also accepts a "
        "record written stable with no verified entry naming a person. kmctl "
        "check --no-drafts then stops listing it.\n\n"
        "Only a person accepts a decision (ADR 0068). An agent asks through the "
        "accept tool of kmctl's MCP server, which shows the person a dialog; "
        "where no dialog shows, the agent runs this only once the person said "
        "accept in chat. CI never accepts: it posts a suggestion the author "
        "commits. To drop a draft instead, delete its file and its line in "
        ".okf/decisions/index.md."
    ),
)
def accept(
    number: Annotated[
        str,
        typer.Argument(
            metavar="12",
            help=(
                "The number of the decision to accept, as in its file name "
                "(0012-...) or without the zeros. kmctl check --no-drafts lists "
                "the ones no person has accepted."
            ),
        ),
    ],
    by: Annotated[
        str | None,
        typer.Option(
            "--by",
            metavar="human:jasper",
            help=(
                "The person who accepts it, as human:<id>: a name or email address. "
                "Written as the verified entry's by. Default: human: and the "
                "login gh api user gives; anything not starting human: is refused."
            ),
        ),
    ] = None,
    path: Annotated[
        Path,
        typer.Option(
            "--path",
            metavar="../other-repo",
            exists=True,
            file_okay=False,
            help="The repository to write in: an existing folder. Default: the current directory.",
        ),
    ] = Path("."),
    as_json: Annotated[
        bool,
        typer.Option(
            "--json",
            help="Print one JSON object (id, path, by, at), for scripts.",
        ),
    ] = False,
) -> None:
    """Accept a decision record: a verified entry names the person, and a draft becomes stable."""
    if by is None:
        by = gh_person()
    if by is None:
        typer.echo(
            "kmctl accept: refused: gh api user gave no login to name who "
            "accepted it; sign in with gh auth login, or give --by human:<id>, "
            "such as --by human:jasper",
            err=True,
        )
        raise typer.Exit(1)
    try:
        result = accept_decision(path, number, by)
    except ConceptError as error:
        typer.echo(f"kmctl accept: refused: {error}", err=True)
        raise typer.Exit(1) from error
    if as_json:
        typer.echo(json.dumps(asdict(result)))
        return
    typer.echo(f"accepted {result.id} by {result.by} ({result.path})")
    typer.echo(next_step("kmctl check --no-drafts"))


_DOCTOR_EPILOG = (
    "Examples:\n\n"
    "  kmctl doctor\n\n"
    "  kmctl doctor --path ../other-repo --json\n\n"
    "  kmctl doctor --scope user\n\n"
    "  kmctl doctor --online\n\n"
    "It prints one line per check on stdout: ok   ID: DETAIL, warn ID: "
    "WHAT IS WRONG; THE FIX, or fail ID: WHAT IS WRONG; THE FIX. A warning is "
    "for what doctor cannot judge from here. Exit 0 when no check fails (a "
    "warning fails nothing), 1 when any fails, 2 for a usage error.\n\n"
    "The checks, by id: kmctl.version (this kmctl's version); dep.uv, "
    "dep.git (on PATH); dep.apm (APM "
    f"{APM_CLI.split('==')[1]} runs from uv's cache, with uv tool run "
    "--offline); dep.claude, dep.agy (on PATH, for each harness "
    "installed; they warn, not fail, since only someone who uses that harness "
    "needs its CLI); "
    "init.okf, init.docs (.okf/index.md and docs/README.md, from kmctl "
    "init; project scope only); kmctl.harness (which harnesses are "
    "installed, from apm.yml targets, apm.lock.yaml and kmctl's hooks; an "
    "opencode install alone counts); "
    "claude.scope (no Claude Code install here, but one at user scope). "
    "Then per harness, claude. or antigravity.: "
    "lock (apm.lock.yaml names kmctl's package at v<this version>); files "
    "(every kmctl file the lock lists for the harness exists with its "
    "sha256); okf-skills (the lock lists okf's four skill folders, okf, "
    "validate, backfill and visualize, and their files are there; it fails "
    "on okf-skills installed as one package, as APM 0.33.0 did); okf-mcp "
    "(okf's MCP server as kmctl's package declares it); kmctl-mcp (kmctl's "
    "own MCP server, kmctl mcp, run by uvx at the release tag of this kmctl, "
    "as kmctl's package declares it). claude.hook (settings.json holds one "
    "kmctl SessionStart hook, which runs the shipped kmctl-briefing.sh; it "
    "fails on the inline hook APM 0.33.0 installed); claude.okf-agents "
    "(okf's agents bundle-weaver and event-analyzer, which kmctl's package "
    "ships for Claude Code, are there); antigravity.hook (the same for "
    ".agents/hooks.json); antigravity.okf-stop (.agents/hooks.json holds no "
    "okf Stop handler as APM 0.33.0 wrote it, which fails there). A failure "
    "only an install made with APM 0.33.0 can have names the one-time switch "
    "in docs/how-to/upgrade-from-v0-18-to-v1-0.md; "
    "antigravity.trust (when agy is on PATH, the "
    "repository is in trustedWorkspaces of "
    "~/.gemini/antigravity-cli/settings.json; it warns, not fails, since "
    "doctor does not check trust given in the Antigravity IDE); "
    "antigravity.okf-mcp-url (--online only). opencode.install (the "
    "opencode install scripts/install_opencode.py stages: the payload is "
    "present, staged by this kmctl's version with the okf commit it pins, "
    "linked once, and opencode is 2.0.24 or newer; under a project's pinned "
    "kmctl a shared payload from another release warns, not fails; it "
    "passes when opencode is not installed, since opencode is not an APM target).\n\n"
    "It writes nothing and uses no network unless --online. The only "
    f"commands it runs are uv tool run --offline --from {APM_CLI} apm "
    "--version, and opencode --version when an opencode install exists; it "
    "never runs claude or agy."
)


@app.command("doctor", epilog=_DOCTOR_EPILOG)
def doctor_cmd(
    path: Annotated[
        Path,
        typer.Option(
            "--path",
            metavar="../other-repo",
            exists=True,
            file_okay=False,
            help="The repository to check: an existing folder. Default: the current directory.",
        ),
    ] = Path("."),
    scope: Annotated[
        Scope,
        typer.Option(
            "--scope",
            metavar="project",
            help=(
                "project (the install in this repository; the default) or user "
                "(the install apm install -g made: "
                "~/.apm/ and $CLAUDE_CONFIG_DIR, by default ~/.claude)."
            ),
        ),
    ] = "project",
    online: Annotated[
        bool,
        typer.Option(
            "--online",
            help=(
                "Also check that okf's MCP script URL, which Antigravity's MCP "
                "server runs with uv, can be fetched. The only check that uses "
                "the network."
            ),
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option(
            "--json",
            help=(
                "Print one JSON object, {ok, checks: [{id, harness, status, ok, "
                "detail, fix}]}, for scripts; status is ok, warn or fail, ok is "
                "true unless status is fail, and fix is null for a passed check."
            ),
        ),
    ] = False,
) -> None:
    """Check kmctl's tools, its installed package per harness and the kmctl init files."""
    result = run_doctor(path, scope, online)
    typer.echo(doctor_json(result) if as_json else render_doctor(result))
    if not result.ok:
        raise typer.Exit(1)


@app.command(
    "mcp",
    epilog=(
        "Examples:\n\n"
        "  kmctl mcp\n\n"
        "A harness that speaks MCP starts this command and talks to it over "
        "stdin and stdout; you do not run it by hand. kmctl's APM package "
        "declares it for Claude Code and Antigravity, at the package's release "
        "tag, and kmctl doctor checks it. Its tools: new, accept, supersede, mv, "
        "check, review_due, schema, decisions and candidates. Each "
        "takes path, "
        "the repository, and returns JSON; a refused call comes back as a tool "
        "error naming the fix. accept asks the person in a dialog and writes "
        "only when they press Accept; a client that cannot show one is refused, "
        "and the person runs kmctl accept N or commits the suggestion "
        "on the pull request. Search and read knowledge with okf's MCP server. "
        "docs/reference/mcp-tools.md lists every tool."
    ),
)
def mcp_cmd() -> None:
    """Serve kmctl's verbs as MCP tools over stdio, for a harness that speaks MCP."""
    from kmctl.mcp_server import server

    server.run("stdio")


def main() -> None:
    """Run the kmctl CLI, or the project's pinned kmctl when its lock pins another release."""
    code = hand_off(sys.argv[1:])
    if code is not None:
        raise SystemExit(code)
    app()
