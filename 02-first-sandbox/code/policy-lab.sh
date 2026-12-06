#!/usr/bin/env bash
# Lesson 02 · Lab 1 in one go: sandbox isolation + network policy.
# Uses the `shell` agent, so no API key is needed.
#
# Usage (from the repository root):
#   ./02-first-sandbox/code/policy-lab.sh
set -euo pipefail
# Git Bash on Windows would rewrite /dev/null and create a file called "nul".
export MSYS_NO_PATHCONV=1

SANDBOX="policy-demo"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORKSPACE="$REPO_ROOT/sample-app"
if command -v cygpath >/dev/null 2>&1; then WORKSPACE="$(cygpath -w "$WORKSPACE")"; fi

step() { printf '\n\033[1;34m▶ %s\033[0m\n' "$*"; }
# Final HTTP status. Don't use the first line of `curl -I`: it is the proxy's and
# says 200 even when the request is blocked.
# Every `sbx exec` here closes standard input: it reads it, so it would swallow
# the Enter keys meant for pause() and never return when input is piped in.
status() { sbx exec "$SANDBOX" -- curl -s -o /dev/null -m 20 -w '%{http_code}\n' "$@" </dev/null || true; }
pause() { read -r -p "  (press Enter to continue)" _ || true; }

cleanup() {
  step "Cleaning up: removing $SANDBOX (its rules go with it)"
  sbx rm --force "$SANDBOX" >/dev/null 2>&1 || true
}
# Never touch a sandbox this script did not create.
existing="$(sbx ls --quiet)"
if grep -Fxq "$SANDBOX" <<<"$existing"; then
  echo "Sandbox '$SANDBOX' already exists. Remove it yourself (sbx rm $SANDBOX) and run this again." >&2
  exit 1
fi

step "Creating sandbox '$SANDBOX' for $WORKSPACE"
sbx create --name "$SANDBOX" shell "$WORKSPACE"
trap cleanup EXIT   # only now is the sandbox ours to remove
sbx ls
pause

step "Inside the sandbox: same path, different machine"
# shellcheck disable=SC2016  # expanded inside the sandbox on purpose
sbx exec "$SANDBOX" -- bash -c 'echo "pwd:  $(pwd)"; echo "home: $HOME"; echo "files:"; ls' </dev/null
pause

step "Private Docker daemon (empty, not your host's)"
sbx exec "$SANDBOX" -- docker ps </dev/null
pause

step "example.com has no rule: blocked (403)"
status https://example.com
pause

step "Allow example.com for this sandbox only (200)"
sbx policy allow network --sandbox "$SANDBOX" example.com
status https://example.com
pause

step "Deny registry.npmjs.org for this sandbox (deny always wins)"
sbx policy deny network --sandbox "$SANDBOX" registry.npmjs.org
sbx policy check network --sandbox "$SANDBOX" registry.npmjs.org || true
pause

step "HTTP rule: POST to example.com blocked (403), GET still works (200)"
sbx policy deny network --sandbox "$SANDBOX" example.com --method POST
echo "POST: $(status -X POST https://example.com)"
echo "GET:  $(status https://example.com)"
pause

step "What Balanced allows without any rule of yours"
for host in gist.github.com storage.googleapis.com pastebin.com; do
  sbx policy check network --sandbox "$SANDBOX" "$host" || true
done
pause

step "Rules you added for this sandbox"
sbx policy ls "$SANDBOX" --wide --created-via added
pause

step "Network log: everything the sandbox tried to reach"
sbx policy log "$SANDBOX"
