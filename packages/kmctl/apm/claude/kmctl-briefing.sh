#!/bin/sh
# kmctl's SessionStart hook for Claude Code (invariant I1). APM deploys this
# file and the hook runs it with sh. It prints the knowledge briefing, and
# when kmctl is missing or fails it says how to install or upgrade it. It
# exits 0 every time, so it never blocks a session.
if ! command -v kmctl >/dev/null 2>&1; then
  echo '[kmctl] kmctl is not installed, so there is no knowledge briefing. Install it with: uv tool install git+https://github.com/JasperHG90/kmctl@v2.1.0#subdirectory=packages/kmctl'
  exit 0
fi
kmctl briefing || echo '[kmctl] kmctl briefing failed; run kmctl briefing in a terminal to see why, or upgrade with uv tool install --force git+https://github.com/JasperHG90/kmctl@v2.1.0#subdirectory=packages/kmctl.'
exit 0
