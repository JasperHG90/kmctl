#!/bin/sh
# kmctl's SessionStart hook for Antigravity (invariant I1). APM deploys this
# file and the hook runs it with sh. Antigravity fails a hook whose stdout is
# not JSON, so it prints the briefing as JSON, or {} when kmctl is missing or
# fails, and exits 0 every time.
if ! command -v kmctl >/dev/null 2>&1; then
  echo '{}'
  exit 0
fi
if out=$(kmctl briefing --format antigravity 2>/dev/null); then
  printf '%s\n' "$out"
else
  echo '{}'
fi
exit 0
