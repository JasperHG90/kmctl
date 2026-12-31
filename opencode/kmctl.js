// The opencode plugin shim for kmctl. Hand-written, dependency-free ESM:
// opencode v2 reads the default export's `id` and `setup(ctx)` and ignores
// named exports, and `Plugin.define` is identity, so this file imports no
// package. It needs opencode v2 (2.0.24 or later); opencode 1.x does not load
// it. `scripts/install_opencode.py` stages the payload this file belongs to
// and links it into opencode's plugins folder.
//
// What it adds to a session:
// - the kmctl briefing, once per session, through ctx.session.hook("context").
//   It never fails a session (invariant I1): with kmctl missing or failing it
//   adds nothing and warns once.
// - the kmctl and bundle MCP servers through ctx.mcp.transform, with
//   `codemode: false` so each tool appears by name on the model's tool list.
//   kmctl runs the installed binary, not a uvx ref; the bundle launcher is
//   okf's own, at the pinned commit.
// - the payload's skills and agents through ctx.skill.transform and
//   ctx.agent.transform, read from wiring.json beside this file. Each
//   registration sits in its own try/catch, so one failure stops nothing.
//
// Set KMCTL_PLUGIN_ROOT when the payload root is not this file's own directory
// (opencode may not resolve a symlinked plugin's real location).

import { spawnSync } from "node:child_process"
import { readFileSync } from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"

const HERE = path.dirname(fileURLToPath(import.meta.url))
const PLUGIN_ROOT = process.env.KMCTL_PLUGIN_ROOT || HERE

// okf's MCP launcher, mirroring packages/kmctl/src/kmctl/plugin.py's
// okf_mcp_launcher() at OKF_COMMIT. tests/test_opencode_shim.py keeps the two
// equal, as the tests keep apm.yml's pins equal.
const BUNDLE_LAUNCHER = 'for d in "$PWD"; do [ -n "$d" ] || continue; d=$(cd "$d" 2>/dev/null && pwd -P) || continue; while :; do if [ -d "$d/.okf" ]; then exec uv run https://raw.githubusercontent.com/scaccogatto/okf-skills/a8b96420de90d102c43cda1693d01ec4f925f2ab/servers/okf_mcp.py "$d/.okf"; fi; [ "$d" = / ] && break; d=$(dirname "$d"); done; done; exec uv run https://raw.githubusercontent.com/scaccogatto/okf-skills/a8b96420de90d102c43cda1693d01ec4f925f2ab/servers/okf_mcp.py .okf'

// The same timeout kmctl's SessionStart hook uses (plugin.py HOOK_TIMEOUT).
const HOOK_TIMEOUT_MS = 10_000

const INSTALL =
  "uv tool install git+https://github.com/JasperHG90/kmctl@v1.4.0#subdirectory=packages/kmctl"

// `Plugin.define` is identity in @opencode/plugin, so this local copy keeps
// the shim free of any dependency.
const Plugin = { define: (plugin) => plugin }

// Per-session briefing state: briefed maps a session to its brief text, or null
// once the briefing failed or the session was deleted (a deleted session never
// receives the brief again). pushed remembers where the brief went - the system
// entries array and the entry itself - so session.deleted can drop it from the
// session's system entries, not merely stop re-adding it.
const briefed = new Map()
const pushed = new Map()
let warned = false

function warn(message) {
  if (!warned) {
    warned = true
    console.error(`[kmctl] ${message}`)
  }
}

// The briefing text, or null when kmctl is missing or fails (I1: add nothing).
function briefing(cwd) {
  try {
    const result = spawnSync("kmctl", ["briefing", "--path", cwd], {
      cwd,
      timeout: HOOK_TIMEOUT_MS,
      encoding: "utf8",
      windowsHide: true,
    })
    if (result.error || result.status !== 0) return null
    return (result.stdout || "").trim() || null
  } catch {
    return null
  }
}

function readWiring() {
  try {
    return JSON.parse(readFileSync(path.join(PLUGIN_ROOT, "wiring.json"), "utf8"))
  } catch {
    return null
  }
}

export default Plugin.define({
  id: "kmctl",
  async setup(ctx) {
    try {
      await ctx.session.hook("context", (event) => {
        const id = event.sessionID
        if (briefed.has(id) && briefed.get(id) === null) return
        if (!briefed.has(id)) {
          const text = briefing(ctx.location?.directory ?? process.cwd())
          briefed.set(id, text)
          if (!text) {
            warn(
              "kmctl is not installed or its briefing failed, so there is no " +
                `knowledge briefing. Install or upgrade it with: ${INSTALL}.`,
            )
          }
        }
        const text = briefed.get(id)
        if (text && !pushed.has(id)) {
          const entry = { type: "text", text }
          pushed.set(id, { system: event.system, entry })
          event.system.push(entry)
        }
      })
    } catch (error) {
      console.error(`[kmctl] could not add the briefing hook: ${error}`)
    }

    let controller = null
    try {
      controller = new AbortController()
      void (async () => {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (event.type === "session.deleted") {
            const id = event.data?.sessionID
            const rec = pushed.get(id)
            if (rec) {
              const at = rec.system.indexOf(rec.entry)
              if (at !== -1) rec.system.splice(at, 1)
              pushed.delete(id)
            }
            briefed.set(id, null)
          }
        }
      })().catch((error) => {
        if (!controller.signal.aborted) console.error(`[kmctl] the event stream failed: ${error}`)
      })
    } catch (error) {
      console.error(`[kmctl] could not follow the session events: ${error}`)
    }

    try {
      await ctx.mcp.transform((editor) => {
        editor.set("kmctl", { type: "local", command: ["kmctl", "mcp"], codemode: false })
        editor.set("bundle", { type: "local", command: ["sh", "-c", BUNDLE_LAUNCHER], codemode: false })
      })
    } catch (error) {
      console.error(`[kmctl] could not register the MCP servers: ${error}`)
    }

    const wiring = readWiring()
    if (!wiring) {
      console.error(`[kmctl] no wiring.json beside the plugin in ${PLUGIN_ROOT}; run scripts/install_opencode.py`)
      return () => controller?.abort()
    }

    try {
      await ctx.skill.transform((editor) => {
        for (const skill of wiring.skills ?? []) {
          try {
            editor.add({ ...skill, path: path.join(PLUGIN_ROOT, skill.path) })
          } catch (error) {
            console.error(`[kmctl] could not register the skill ${skill.name}: ${error}`)
          }
        }
      })
    } catch (error) {
      console.error(`[kmctl] could not register the skills: ${error}`)
    }

    try {
      await ctx.agent.transform((editor) => {
        for (const agent of wiring.agents ?? []) {
          try {
            editor.update(agent.id, (draft) => {
              draft.description = agent.description
              draft.mode = "subagent"
              draft.system = agent.system
              const denied = draft.permissions.some(
                (rule) => rule.action === "subagent" && rule.resource === "*" && rule.effect === "deny",
              )
              if (!denied) draft.permissions.push({ action: "subagent", resource: "*", effect: "deny" })
            })
          } catch (error) {
            console.error(`[kmctl] could not register the agent ${agent.id}: ${error}`)
          }
        }
      })
    } catch (error) {
      console.error(`[kmctl] could not register the agents: ${error}`)
    }

    return () => controller?.abort()
  },
})