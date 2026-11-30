#!/usr/bin/env bash
# Headless run: Claude Code calls the tool; events.jsonl records the client's
# capabilities and what the elicitation returned. Interactive check: see README.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
rm -f "$here/events.jsonl"
claude -p "Call the accept_decision tool from the elicit-spike MCP server with decision 0061, then report its exact result." \
  --mcp-config "$here/mcp.json" --strict-mcp-config \
  --allowedTools "mcp__elicit-spike__accept_decision" --output-format json
echo; cat "$here/events.jsonl"
