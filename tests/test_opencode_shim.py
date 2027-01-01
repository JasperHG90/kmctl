"""The opencode plugin shim, loaded under node with a stub ctx (eval rows r1-r7).

The shim is ``opencode/kmctl.js``, a static ESM file with no dependencies:
opencode v2 reads its default export's ``id`` and ``setup(ctx)``, and
``Plugin.define`` is identity, so the file imports no package. Each test loads
the file the way opencode does and drives it through a stub ctx, with a fake
``kmctl`` on PATH where a briefing is needed. Without node the tests skip.

The skills and agents come from ``wiring.json`` beside the shim (the payload
``scripts/install_opencode.py`` stages), so the tests point ``KMCTL_PLUGIN_ROOT``
at a scratch payload with their own wiring file.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SHIM = ROOT / "opencode" / "kmctl.js"
NODE = shutil.which("node")

#: The six skills the shim must register, by name: kmctl's two, then okf's four.
SIX_SKILLS = ("decision-gaps", "write-docs", "okf", "validate", "backfill", "visualize")
#: The two agents, translated from the package's copies.
AGENTS = ("bundle-weaver", "event-analyzer")

#: Loads the shim as opencode v2 does, with a stub ctx, and drives one mode.
#:
#: Modes:
#: - ``brief``: calls the context hook twice for session s1 (two model calls,
#:   each with a fresh system array, as opencode rebuilds it) and once for s2.
#: - ``deleted``: calls it for s1, fires session.deleted, calls it for s1 again
#:   with a fresh array; a deleted session never receives the brief again.
#: - ``mcp``: runs ctx.mcp.transform with a recording editor.
#: - ``skills``: runs ctx.skill.transform; ``SKILL_THROW`` makes one add throw.
#: - ``agents``: runs ctx.agent.transform; ``AGENT_THROW`` makes one update throw.
HARNESS = """\
const [file, mode, work] = process.argv.slice(2)
import(file).then(async ({ default: plugin }) => {
  const out = { id: plugin.id, errors: [], set: {}, added: [], updated: {}, hooked: false }
  const sessions = {}
  const queue = []
  let waiter = null
  const stream = {
    push(event) { queue.push(event); if (waiter) { const w = waiter; waiter = null; w() } },
    [Symbol.asyncIterator]() {
      return {
        next() {
          if (queue.length) return Promise.resolve({ done: false, value: queue.shift() })
          return new Promise((resolve) => { waiter = () => resolve({ done: false, value: queue.shift() }) })
        },
      }
    },
  }
  const entries = (id) => (sessions[id] ??= [])
  let hookCb = null
  const ctx = {
    location: { directory: work },
    session: { hook: async (name, cb) => { if (name === "context") { out.hooked = true; hookCb = cb } }, },
    event: { subscribe: () => stream },
    mcp: { transform: async (cb) => cb({ set: (name, entry) => { out.set[name] = entry } }) },
    skill: {
      transform: async (cb) => cb({
        add: (skill) => {
          if (!skill.content) throw new Error("skill missing content: " + skill.name)
          const throwOn = process.env.SKILL_THROW
          if (throwOn && skill.name === throwOn) throw new Error("skill add failed: " + skill.name)
          out.added.push(skill)
        },
      }),
    },
    agent: {
      transform: async (cb) => cb({
        update: (id, apply) => {
          if (process.env.AGENT_THROW === id) throw new Error("agent update failed: " + id)
          const draft = { description: "", system: "", permissions: [{ action: "*", resource: "*", effect: "allow" }] }
          apply(draft)
          out.updated[id] = draft
        },
      }),
    },
  }
  try { await plugin.setup(ctx) } catch (error) { out.errors.push("setup: " + String(error)) }
  const tick = () => new Promise((resolve) => setTimeout(resolve, 20))
  if (mode === "brief" || mode === "deleted") {
    if (!out.hooked) { process.stdout.write(JSON.stringify(out)); return }
    const call = async (id, system) => {
      try { await hookCb({ system, sessionID: id }) } catch (error) { out.errors.push("hook: " + String(error)) }
    }
    // opencode rebuilds a session's system entries for every model call, so
    // each call gets a fresh array; the shim must push the brief into each.
    if (mode === "brief") {
      const first = []
      const second = []
      const s2 = []
      await call("s1", first); await call("s1", second); await call("s2", s2)
      out.counts = { first: first.length, second: second.length, s2: s2.length }
      out.texts = { first, second, s2 }
    } else {
      await call("s1", entries("s1"))
      out.counts = { first: entries("s1").length }
      stream.push({ type: "session.deleted", data: { sessionID: "s1" } })
      await tick()
      await call("s1", entries("s1-after"))
      out.counts.after = entries("s1-after").length
    }
  } else if (mode === "mcp" || mode === "skills" || mode === "agents") {
    await tick()
  }
  process.stdout.write(JSON.stringify(out))
})
"""


def _wiring(tmp_path: Path, *, skills: tuple[str, ...] = SIX_SKILLS) -> Path:
    """A payload folder with a wiring.json, as the installer stages."""
    root = tmp_path / "payload"
    (root / "skills").mkdir(parents=True)
    wiring = {
        "skills": [
            {
                "id": name,
                "name": name,
                "description": f"{name} skill",
                "path": f"skills/{name}/SKILL.md",
                "content": f"# {name}\n\nSkill body.",
            }
            for name in skills
        ],
        "agents": [
            {
                "id": name,
                "description": f"{name} agent",
                "system": f"# {name}\n\nSystem prompt.",
            }
            for name in AGENTS
        ],
    }
    (root / "wiring.json").write_text(json.dumps(wiring))
    return root


def _fake_kmctl(tmp_path: Path, *, exit: int = 0) -> Path:
    """A fake ``kmctl`` on PATH: prints the brief text, or exits nonzero.

    With ``KMCTL_CALL_LOG`` set, each run appends a line to that file, so a
    test can count how many times the shim invoked kmctl.
    """
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    script = bin_dir / "kmctl"
    if exit == 0:
        script.write_text(
            "#!/bin/sh\n"
            'if [ -n "$KMCTL_CALL_LOG" ]; then echo called >> "$KMCTL_CALL_LOG"; fi\n'
            'echo "BRIEF-OK: the knowledge briefing"\n'
        )
    else:
        script.write_text("#!/bin/sh\necho 'boom' >&2\nexit 1\n")
    script.chmod(0o755)
    return bin_dir


def _run(
    tmp_path: Path,
    mode: str,
    *,
    kmctl: str | None = None,
    wiring: Path | None = None,
    env: dict[str, str] | None = None,
    shim: Path = SHIM,
) -> subprocess.CompletedProcess:
    """Load the shim under node as opencode 2.x does and drive ``mode``."""
    if NODE is None:
        pytest.skip("node is not installed")
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    path = "/usr/bin:/bin"
    if kmctl is not None:
        path = f"{kmctl}:{path}"
    run_env = {"PATH": path}
    if wiring is not None:
        run_env["KMCTL_PLUGIN_ROOT"] = str(wiring)
    run_env.update(env or {})
    harness = tmp_path / "harness.mjs"
    harness.write_text(HARNESS)
    return subprocess.run(
        [NODE, str(harness), shim.as_uri(), mode, str(work)],
        capture_output=True,
        text=True,
        check=False,
        env=run_env,
        timeout=60,
    )


def _out(done: subprocess.CompletedProcess) -> dict:
    if done.returncode != 0:
        pytest.fail(f"the shim harness failed: {done.stderr}")
    return json.loads(done.stdout)


def _brief_entries(out: dict) -> list[str]:
    return [
        entry["text"] for session in out.get("texts", {}).values() for entry in session
    ]


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_brief_joins_system_prompt_once_per_session(tmp_path: Path) -> None:
    """r1: the brief is computed once per session but pushed into every call's
    system entries; kmctl runs once per session, not once per call."""
    kmctl = _fake_kmctl(tmp_path)
    log = tmp_path / "kmctl-calls.log"
    out = _out(
        _run(tmp_path, "brief", kmctl=str(kmctl), env={"KMCTL_CALL_LOG": str(log)})
    )
    assert out["hooked"], "the shim never registered a context hook"
    # Two model calls for s1 and one for s2: each fresh system array holds
    # exactly the brief - opencode rebuilds the entries for every call.
    assert out["counts"] == {"first": 1, "second": 1, "s2": 1}, out["counts"]
    texts = _brief_entries(out)
    assert all("BRIEF-OK" in text for text in texts), texts
    calls = log.read_text().splitlines()
    assert len(calls) == 2, f"kmctl ran {len(calls)} times, expected once per session"


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_brief_dropped_on_session_deleted(tmp_path: Path) -> None:
    """r2: session.deleted tombstones the session - no later call gets the brief."""
    kmctl = _fake_kmctl(tmp_path)
    out = _out(_run(tmp_path, "deleted", kmctl=str(kmctl)))
    assert out["hooked"], "the shim never registered a context hook"
    # first: the brief landed on the session's first call; after: a call after
    # session.deleted receives nothing - a deleted session never re-briefs.
    assert out["counts"] == {"first": 1, "after": 0}, out["counts"]


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_kmctl_absent_or_failing_warns_once_and_adds_nothing(tmp_path: Path) -> None:
    """r3: I1 fails open - no brief, no throw, one warning for absent and failing kmctl."""
    for label, kmctl in (
        ("absent", None),
        ("failing", str(_fake_kmctl(tmp_path, exit=1))),
    ):
        done = _run(tmp_path, "brief", kmctl=kmctl)
        assert done.returncode == 0, f"{label}: the shim threw: {done.stderr}"
        out = json.loads(done.stdout)
        assert out["hooked"], f"{label}: no context hook"
        assert out["counts"] == {"first": 0, "second": 0, "s2": 0}, (
            f"{label}: a brief was added: {out['counts']}"
        )
        warnings = [
            line
            for line in done.stderr.splitlines()
            if "[kmctl]" in line and "knowledge briefing" in line
        ]
        assert len(warnings) == 1, (
            f"{label}: warned {len(warnings)} times, expected once"
        )


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_kmctl_mcp_server_entry(tmp_path: Path) -> None:
    """r4: kmctl is registered as the installed binary, with codemode false."""
    out = _out(_run(tmp_path, "mcp"))
    entry = out["set"].get("kmctl")
    assert entry == {"type": "local", "command": ["kmctl", "mcp"], "codemode": False}, (
        entry
    )


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_bundle_launcher_matches_plugin_py(tmp_path: Path) -> None:
    """r5: the bundle launcher the shim registers equals plugin.okf_mcp_launcher()."""
    from kmctl.plugin import okf_mcp_launcher

    out = _out(_run(tmp_path, "mcp"))
    entry = out["set"].get("bundle")
    assert entry is not None, "no bundle MCP server registered"
    assert entry.get("command") == ["sh", "-c", okf_mcp_launcher()], entry.get(
        "command"
    )
    assert entry.get("codemode") is False, entry


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_six_skills_registered(tmp_path: Path) -> None:
    """r6: six skills, each add in its own try/catch so one failure does not stop the rest."""
    wiring = _wiring(tmp_path)
    out = _out(_run(tmp_path, "skills", wiring=wiring))
    names = sorted(skill["name"] for skill in out["added"])
    assert names == sorted(SIX_SKILLS), names
    for skill in out["added"]:
        assert skill.get("content"), f"{skill['name']} was registered without content"
        assert Path(skill["path"]).is_absolute(), skill["path"]
        assert str(skill["path"]).startswith(str(wiring)), skill["path"]

    # One failing add must not stop the others.
    out = _out(_run(tmp_path, "skills", wiring=wiring, env={"SKILL_THROW": "validate"}))
    names = sorted(skill["name"] for skill in out["added"])
    assert names == sorted(s for s in SIX_SKILLS if s != "validate"), names


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_plugin_root_defaults_to_the_shims_own_directory(tmp_path: Path) -> None:
    """f1: with no KMCTL_PLUGIN_ROOT, wiring.json beside the shim is found."""
    payload = _wiring(tmp_path)
    shutil.copy(SHIM, payload / "kmctl.js")
    out = _out(_run(tmp_path, "skills", shim=payload / "kmctl.js"))
    assert not out["errors"], out["errors"]
    names = sorted(skill["name"] for skill in out["added"])
    assert names == sorted(SIX_SKILLS), names


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_agents_registered_as_subagents(tmp_path: Path) -> None:
    """r7: both agents become subagents, no model, deny-only rules, isolated failures."""
    wiring = _wiring(tmp_path)
    out = _out(_run(tmp_path, "agents", wiring=wiring))
    for name in AGENTS:
        draft = out["updated"].get(name)
        assert draft is not None, f"{name} was never updated"
        assert draft["mode"] == "subagent", draft
        assert "model" not in draft or draft["model"] is None, draft
        assert draft["description"] and draft["system"], draft
        added = [
            rule for rule in draft["permissions"] if rule is not draft["permissions"][0]
        ]
        assert added, f"{name}: no permission rule was appended"
        for rule in added:
            assert rule["effect"] == "deny", (
                f"{name}: an allow rule was appended: {rule}"
            )

    # One agent's throwing update must not prevent the other's.
    out = _out(
        _run(tmp_path, "agents", wiring=wiring, env={"AGENT_THROW": "bundle-weaver"})
    )
    assert "event-analyzer" in out["updated"], out["updated"]
    assert "bundle-weaver" not in out["updated"]
