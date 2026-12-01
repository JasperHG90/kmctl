#!/usr/bin/env bash
# Does agy 1.5.20 start a uvx git+ MCP server declared in a project's .agents/mcp_config.json and offer its tools?
# Exit 0 only when the agent names the server's namespaces tool.
set -u
cd "/tmp/claude-1000/-home-vscode-workspace/9e33bfb6-10a6-4721-8cae-0e7516e0919f/scratchpad/agy-launch"
cat .agents/mcp_config.json
out=$(timeout 240 agy -p "Without calling any tool, list the names of the tools you have from the kmaudit-probe MCP server, one per line." --print-timeout 200s < /dev/null 2>&1)
echo "$out"
echo "$out" | grep -qi "namespaces"
