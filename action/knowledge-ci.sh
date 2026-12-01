#!/usr/bin/env bash
# The kmctl GitHub Action's checks, in one script the tests run locally (ADR 0005).
# Runs in the repository to check. Runs kmctl check alone, writes its report to
# $GITHUB_STEP_SUMMARY (or stdout), and fails when it fails. Review due runs
# on demand, never here (ADR 0070).
set -u

summary="${GITHUB_STEP_SUMMARY:-/dev/stdout}"

# kmctl check --base compares this branch with the base branch, which needs
# more history than the one commit actions/checkout fetches by default.
if [ "$(git rev-parse --is-shallow-repository 2>/dev/null)" = "true" ]; then
  if ! git fetch --quiet --unshallow; then
    echo "note: could not fetch full history; kmctl check --base may not find where the branch started." >&2
  fi
fi

# KMCTL_DRAFTS (the drafts input): fail-when-ready fails on a draft decision
# only on a pull request that is ready for review, read from the event GitHub
# wrote to $GITHUB_EVENT_PATH; fail always fails on one; pass never does (ADR 0050).
# On a pull request only the drafts it adds count; see --base below.
drafts="${KMCTL_DRAFTS:-fail-when-ready}"
check_args=()
case "$drafts" in
  fail) check_args=(--no-drafts) ;;
  pass) ;;
  fail-when-ready)
    case "${GITHUB_EVENT_NAME:-}" in
      pull_request | pull_request_target)
        ready=$(python3 -c 'import json, sys; print(str(not json.load(open(sys.argv[1]))["pull_request"].get("draft", False)).lower())' "${GITHUB_EVENT_PATH:-}" 2>/dev/null)
        [ "$ready" = "true" ] && check_args=(--no-drafts)
        ;;
    esac
    ;;
  *)
    echo "kmctl action: drafts must be fail-when-ready, fail or pass, not '$drafts'." >&2
    exit 1
    ;;
esac

# On a pull request, GITHUB_BASE_REF names the base branch. A checkout with
# fetch-depth: 0 already has origin/BASE; fetch it only when it is missing,
# since a fetch fails in a private repository checked out with
# persist-credentials: false. kmctl check --base then fails a new decision
# whose number the base gives to another file, naming the call to kmctl's mv
# tool that fixes it; holds to the length caps only the decision records the pull request
# adds; and with --no-drafts fails only on the drafts it adds: a draft already
# on the base never fails it (ADR 0072). --base is passed on every pull
# request, whatever the drafts input, even if the fetch failed, so kmctl
# refuses with the fix rather than checking the wrong records. A push has no
# GITHUB_BASE_REF and gets no --base.
base_ref="origin/${GITHUB_BASE_REF:-}"
if [ -n "${GITHUB_BASE_REF:-}" ]; then
  git rev-parse --verify --quiet "$base_ref^{commit}" >/dev/null ||
    git fetch --quiet origin "+refs/heads/$GITHUB_BASE_REF:refs/remotes/$base_ref" 2>/dev/null
  check_args+=(--base "$base_ref")
fi

{
  echo "## kmctl check"
  echo
  case " ${check_args[*]-} " in
    *" --no-drafts "*) echo "Draft decisions fail (drafts: $drafts)." ;;
    *) echo "Draft decisions pass here (drafts: $drafts)." ;;
  esac
  echo
  echo '```'
} >> "$summary"
kmctl check ${check_args[@]+"${check_args[@]}"} >> "$summary" 2>&1
status=$?
echo '```' >> "$summary"

# The reasons went to the job summary, which the job log does not show: say so
# in the log, with a link to the run whose summary page holds them.
if [ "$status" -ne 0 ] && [ "$summary" != /dev/stdout ]; then
  where="the run's summary page"
  if [ -n "${GITHUB_SERVER_URL:-}" ] && [ -n "${GITHUB_REPOSITORY:-}" ] && [ -n "${GITHUB_RUN_ID:-}" ]; then
    url="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
    [ -n "${GITHUB_RUN_ATTEMPT:-}" ] && url="$url/attempts/$GITHUB_RUN_ATTEMPT"
    where="$where: $url"
  fi
  echo "::error title=kmctl::kmctl check failed; the reasons are on $where"
fi

exit "$status"
