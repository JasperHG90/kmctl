"""Serve one local page on which the operator labels the decision-quality gold set.

The page shows the new bar's sentence and asks four things:

1. for each of the 30 sampled changes (its real subject, and its message,
   plan intent and files as decision-gaps' ``hide.py`` shows them): does it
   need a decision record under the bar? The subject is not stripped: the
   person labels the truth, and a stripped subject is blank when it names
   the decision.
2. for each yes: accept or edit the draft Decision sentence;
3. for 10 decision records and their 10 short-shape rewrites from
   spike:kmctl-short-decisions/1, in a fixed mixed order: can a teammate get
   it in 30 seconds, 1 to 5?
4. once ``results/baseline/records.jsonl`` exists: for up to 20 written
   records, does each match the gold sentence on choice, rejected option and
   reason?

Every answer is saved to ``results/gold.json`` the moment it is given, with
``by: human:LOGIN`` and the time, and the page loads what is saved, so a stop
resumes. gold.json also stores the bar sentence the page showed; the server
refuses to start on a gold.json labelled against a different one. It uses
only the standard library and listens on 127.0.0.1.

Usage::

    python3 scripts/label.py --login LOGIN [--port 8765]
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import threading
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from common import BAR, RESULTS, ROOT, read_jsonl, sample_units, section, shown_change

KINDS = ("record", "decision", "rating", "match")
RATED = ("0005", "0007", "0009", "0014", "0023", "0042", "0043", "0051", "0057", "0059")
MATCH_ITEMS = 20


class BadAnswer(ValueError):
    """An answer the page should not have sent: unknown kind, empty key or a value of the wrong type."""


class Gold:
    """The gold labels file, written whole after every answer."""

    def __init__(self, path: Path, login: str) -> None:
        """Open ``path`` for ``login``; refuse a file labelled against another bar sentence."""
        self.path = path
        self.login = login
        self.lock = threading.Lock()
        self.data: dict[str, Any] = json.loads(path.read_text()) if path.exists() else {}
        if self.data.get("bar", BAR) != BAR:
            raise SystemExit(f"{path} was labelled against another bar sentence; label into a new file")
        for kind in KINDS:
            self.data.setdefault(kind, {})

    def answer(self, kind: str, key: str, value: object) -> dict[str, Any]:
        """Check one answer, save it with the human mark and the time, and return the whole gold set."""
        check(kind, key, value)
        with self.lock:
            self.data["bar"] = BAR
            self.data[kind][key] = {
                "value": value,
                "by": f"human:{self.login}",
                "at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            ordered = {"bar": BAR, **{k: self.data[k] for k in KINDS}}
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(ordered, indent=2) + "\n")
            os.replace(tmp, self.path)
            return ordered


def check(kind: str, key: str, value: object) -> None:
    """Raise BadAnswer unless ``value`` is the right type for ``kind``.

    A record or match answer is a boolean, a decision a non-empty sentence,
    and a rating a whole number from 1 to 5.
    """
    if kind not in KINDS:
        raise BadAnswer(f"unknown kind {kind!r}; one of {', '.join(KINDS)}")
    if not isinstance(key, str) or not key.strip():
        raise BadAnswer("key is empty")
    if kind in ("record", "match") and not isinstance(value, bool):
        raise BadAnswer(f"a {kind} answer is true or false")
    if kind == "decision" and (not isinstance(value, str) or not value.strip()):
        raise BadAnswer("a decision answer is a non-empty sentence")
    if kind == "rating" and (isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5):
        raise BadAnswer("a rating is a whole number from 1 to 5")


def rating_items() -> list[dict[str, str]]:
    """The 20 records to rate: each ADR in ``RATED`` as it is now and as the spike rewrote it, in a fixed mixed order."""
    items = []
    for number in RATED:
        original = next((ROOT / ".okf" / "decisions").glob(f"{number}-*.md"))
        items.append({"key": f"original/{number}", "text": original.read_text()})
        items.append({"key": f"rewrite/{number}", "text": (RESULTS / "rewrites" / f"{number}.md.txt").read_text()})
    return sorted(items, key=lambda item: hashlib.sha256(item["key"].encode()).hexdigest())


def match_items(results: Path = RESULTS, arm: str = "baseline") -> list[dict[str, Any]]:
    """Up to ``MATCH_ITEMS`` records the arm wrote on its first sample, one per change in sample order."""
    items = []
    for row in read_jsonl(results / arm / "records.jsonl"):
        if row["sample"] != 0 or not row.get("revised"):
            continue
        record = row["revised"][0]
        items.append(
            {
                "key": f"{arm}/{row['sha']}/0/0",
                "sha": row["sha"],
                "title": record["title"],
                "decision": section(record["body"], "Decision") or record["body"],
            }
        )
    return items[:MATCH_ITEMS]


def page_data() -> dict[str, Any]:
    """Everything the page shows, built from the committed results."""
    drafts = json.loads((RESULTS / "drafts.json").read_text())["drafts"]
    units = []
    for unit in sample_units():
        shown = shown_change(ROOT, unit)
        units.append(
            {
                "sha": unit["sha"],
                # The person labels the truth, so the card shows the real subject: the
                # stripped one is blank when it names the decision (changes 7, 11, 19, 23).
                "subject": unit["subject"],
                "message": shown["message"],
                "intent": shown["intent"],
                "files": [f"{s} {p}" for s, p in shown["files"]],
                "draft": drafts.get(unit["sha"], {}).get("text", ""),
            }
        )
    return {"units": units, "ratings": rating_items(), "matches": match_items()}


def render(data: dict[str, Any], gold: dict[str, Any]) -> str:
    """The labelling page, with the data and the saved answers inlined."""
    inline = json.dumps({"data": data, "gold": gold}).replace("</", "<\\/")
    return PAGE.replace("{{BAR}}", html.escape(BAR)).replace("{{STATE}}", inline)


def make_server(gold_path: Path, data: dict[str, Any], login: str, host: str, port: int) -> ThreadingHTTPServer:
    """A server for the page on ``host:port`` (0 picks a free port) that saves answers to ``gold_path``."""
    gold = Gold(gold_path, login)

    class Handler(BaseHTTPRequestHandler):
        """GET / for the page, GET /state for the saved answers, POST /answer to save one."""

        def _send(self, status: int, body: str, kind: str) -> None:
            """Send ``body`` with ``status`` and content type ``kind``."""
            raw = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802 - the name http.server calls
            """Serve the page or the saved answers."""
            if self.path == "/":
                self._send(200, render(data, gold.data), "text/html")
            elif self.path == "/state":
                self._send(200, json.dumps(gold.data), "application/json")
            else:
                self._send(404, "not found", "text/plain")

        def do_POST(self) -> None:  # noqa: N802 - the name http.server calls
            """Save one answer: a JSON object with kind, key and value."""
            if self.path != "/answer":
                self._send(404, "not found", "text/plain")
                return
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                saved = gold.answer(body.get("kind"), body.get("key"), body.get("value"))
            except (BadAnswer, json.JSONDecodeError, AttributeError) as error:
                self._send(400, json.dumps({"error": str(error)}), "application/json")
                return
            self._send(200, json.dumps(saved), "application/json")

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - http.server's signature
            """Keep the terminal quiet: answers are in gold.json."""

    return ThreadingHTTPServer((host, port), Handler)


def main() -> int:
    """Start the page and serve until interrupted."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--login", required=True, help="your GitHub login, saved as by: human:LOGIN on each answer")
    parser.add_argument("--port", type=int, default=8765, help="the local port to listen on (default 8765)")
    parser.add_argument("--gold", type=Path, default=RESULTS / "gold.json", help="where answers go (default results/gold.json)")
    args = parser.parse_args()
    server = make_server(args.gold, page_data(), args.login, "127.0.0.1", args.port)
    print(f"Labelling page: http://127.0.0.1:{server.server_address[1]}/  (answers go to {args.gold}; Ctrl-C stops)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Decision gold set</title>
<style>
  :root { --bg: #fbfaf7; --fg: #1d1d1b; --muted: #6b6a66; --line: #dddad2; --card: #ffffff; --accent: #2f5d8a; --ok: #2e7d4f; }
  @media (prefers-color-scheme: dark) {
    :root { --bg: #171716; --fg: #ecebe7; --muted: #a3a19b; --line: #383733; --card: #22211f; --accent: #8ab4dd; --ok: #7cc79b; }
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--fg); font: 15px/1.5 system-ui, sans-serif; }
  main { max-width: 900px; margin: 0 auto; padding: 16px; }
  header { position: sticky; top: 0; background: var(--bg); border-bottom: 1px solid var(--line); padding: 10px 0; z-index: 1; }
  h1 { font-size: 20px; margin: 0 0 4px; }
  h2 { font-size: 17px; margin: 32px 0 8px; }
  .bar { border-left: 4px solid var(--accent); padding: 8px 12px; background: var(--card); margin: 12px 0; }
  .progress { color: var(--muted); font-size: 13px; }
  .card { background: var(--card); border: 1px solid var(--line); border-radius: 6px; padding: 12px 14px; margin: 12px 0; }
  .card.done { border-color: var(--ok); }
  .meta { color: var(--muted); font-size: 13px; }
  details { margin: 6px 0; }
  pre { white-space: pre-wrap; font-size: 13px; max-height: 360px; overflow: auto; }
  textarea { width: 100%; min-height: 64px; font: inherit; padding: 6px; background: var(--bg); color: var(--fg); border: 1px solid var(--line); border-radius: 4px; }
  button { font: inherit; padding: 4px 12px; margin: 4px 6px 4px 0; border: 1px solid var(--line); border-radius: 4px; background: var(--bg); color: var(--fg); cursor: pointer; }
  button.on { background: var(--accent); border-color: var(--accent); color: var(--bg); }
  .saved { color: var(--ok); font-size: 13px; margin-left: 6px; }
</style>
</head>
<body>
<main>
<header>
  <h1>Decision gold set</h1>
  <div class="progress" id="progress"></div>
</header>
<div class="bar"><strong>The bar.</strong> {{BAR}}</div>
<p class="meta">Each answer saves the moment you give it. Close the page whenever you like; it opens where you stopped.</p>
<h2>1 and 2. Does the change need a decision record? If yes, fix the draft Decision sentence.</h2>
<div id="units"></div>
<h2>3. Can a teammate get this record in 30 seconds? 1 = no, 5 = easily.</h2>
<div id="ratings"></div>
<h2>4. Does the written record match your Decision sentence?</h2>
<div id="matches"></div>
</main>
<script>
const STATE = {{STATE}};
const DATA = STATE.data;
let GOLD = STATE.gold;
for (const kind of ["record", "decision", "rating", "match"]) GOLD[kind] = GOLD[kind] || {};

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  Object.assign(node, attrs || {});
  for (const child of children) node.append(child);
  return node;
}
function saved(kind, key) { return GOLD[kind][key] ? GOLD[kind][key].value : undefined; }
// Each card fills its own box and refills only that box after an answer, so
// an unsaved edit in another card stays.
function card(fill, item, n) {
  const box = el("div", {className: "card"});
  const refresh = () => { box.replaceChildren(); fill(box, item, n, refresh); progress(); };
  fill(box, item, n, refresh);
  return box;
}
async function answer(kind, key, value, refresh) {
  const response = await fetch("/answer", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({kind, key, value})});
  if (!response.ok) { alert((await response.json()).error); return; }
  GOLD = await response.json();
  refresh();
}
function choices(kind, key, options, refresh) {
  const row = el("div");
  for (const [label, value] of options) {
    const button = el("button", {textContent: label, className: saved(kind, key) === value ? "on" : ""});
    button.onclick = () => answer(kind, key, value, refresh);
    row.append(button);
  }
  return row;
}
function unitCard(box, unit, n, refresh) {
  const record = saved("record", unit.sha);
  box.classList.toggle("done", record === false || Boolean(saved("decision", unit.sha)));
  box.append(el("div", {className: "meta", textContent: "Change " + (n + 1) + " of " + DATA.units.length + " · " + unit.sha.slice(0, 8)}));
  box.append(el("div", {}, el("strong", {textContent: unit.subject})));
  if (unit.message) box.append(el("p", {textContent: unit.message}));
  if (unit.intent) box.append(el("details", {}, el("summary", {textContent: "Plan intent"}), el("p", {textContent: unit.intent})));
  box.append(el("details", {}, el("summary", {textContent: unit.files.length + " files changed"}), el("pre", {textContent: unit.files.join("\n")})));
  box.append(choices("record", unit.sha, [["Needs a record", true], ["No record", false]], refresh));
  if (record === true) {
    const text = el("textarea", {value: saved("decision", unit.sha) || unit.draft});
    const keep = el("button", {textContent: saved("decision", unit.sha) ? "Save edit" : "Accept"});
    keep.onclick = () => answer("decision", unit.sha, text.value, refresh);
    box.append(el("div", {className: "meta", textContent: "We chose X over Y because Z."}), text, keep);
    if (saved("decision", unit.sha)) box.append(el("span", {className: "saved", textContent: "saved"}));
  }
}
function ratingCard(box, item, n, refresh) {
  box.classList.toggle("done", Boolean(saved("rating", item.key)));
  box.append(el("div", {className: "meta", textContent: "Record " + (n + 1) + " of " + DATA.ratings.length}));
  box.append(el("details", {}, el("summary", {textContent: "Read the record"}), el("pre", {textContent: item.text.replace(/^---[\s\S]*?\n---\n/, "")})));
  box.append(choices("rating", item.key, [1, 2, 3, 4, 5].map(v => [String(v), v]), refresh));
}
function matchCard(box, item, n, refresh) {
  const gold = saved("decision", item.sha);
  box.append(el("div", {}, el("strong", {textContent: item.title})));
  box.append(el("p", {className: "meta", textContent: "Written: " + item.decision}));
  box.append(el("p", {className: "meta", textContent: "Yours: " + (gold || "(no Decision sentence saved for this change)")}));
  const labels = {choice: "Same choice?", rejected: "Same rejected option?", reason: "Same reason?"};
  for (const field of ["choice", "rejected", "reason"]) {
    box.append(el("div", {className: "meta", textContent: labels[field]}), choices("match", item.key + "/" + field, [["Yes", true], ["No", false]], refresh));
  }
}
function progress() {
  const done = DATA.units.filter(u => saved("record", u.sha) === false || saved("decision", u.sha)).length;
  const ratings = DATA.ratings || [], matches = DATA.matches || [];
  const rated = ratings.filter(i => saved("rating", i.key)).length;
  document.getElementById("progress").textContent = "Changes " + done + "/" + DATA.units.length + " · ratings " + rated + "/" + ratings.length + " · match answers " + Object.keys(GOLD.match).length + "/" + matches.length * 3;
}
function render() {
  document.getElementById("units").replaceChildren(...DATA.units.map((u, n) => card(unitCard, u, n)));
  document.getElementById("ratings").replaceChildren(...(DATA.ratings || []).map((r, n) => card(ratingCard, r, n)));
  const matches = DATA.matches || [];
  document.getElementById("matches").replaceChildren(...(matches.length ? matches.map((m, n) => card(matchCard, m, n)) : [el("p", {className: "meta", textContent: "Comes after the baseline run."})]));
  progress();
}
render();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    raise SystemExit(main())
