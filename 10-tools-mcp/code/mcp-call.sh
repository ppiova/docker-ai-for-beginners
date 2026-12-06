#!/bin/sh
# mcp-call.sh - talk to the MCP gateway of a sandbox with curl, with no model.
#
# Run it INSIDE a sandbox, from the repository root:
#   sbx exec SANDBOX -- sh 10-tools-mcp/code/mcp-call.sh list
#   sbx exec SANDBOX -- sh 10-tools-mcp/code/mcp-call.sh call list_tickets
#   sbx exec SANDBOX -- sh 10-tools-mcp/code/mcp-call.sh call get_ticket id=T-101
#
# Arguments of a tool are written key=value. Several calls in one run share one
# MCP session, in order:
#   ... mcp-call.sh call mcp-find query=helpdesk mcp-add name=helpdesk-admin
#
# It uses no token: anything that runs in the sandbox can do the same.
set -eu

URL="${MCP_GATEWAY_URL:?Run this inside a sandbox: MCP_GATEWAY_URL is not set}"
HEADERS="$(mktemp)"
trap 'rm -f "$HEADERS"' EXIT
SESSION=""

# POST one JSON-RPC message and print the JSON of the answer.
post() {
  body="$1"
  set --
  if [ -n "$SESSION" ]; then
    set -- -H "Mcp-Session-Id: $SESSION"
  fi
  curl -sS -m 60 -D "$HEADERS" -X POST "$URL" \
    -H 'Content-Type: application/json' \
    -H 'Accept: application/json, text/event-stream' \
    "$@" -d "$body" | sed -n 's/^data: //p'
}

# Every MCP session starts with the same two messages.
post '{"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"mcp-call","version":"0.1.0"}}}' > /dev/null
SESSION="$(grep -i '^mcp-session-id:' "$HEADERS" | tr -d '\r' | awk '{print $2}')"
post '{"jsonrpc":"2.0","method":"notifications/initialized"}' > /dev/null

case "${1:-}" in
  list)
    post '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | jq -r '.result.tools[].name' | sort
    ;;
  call)
    shift
    n=1
    while [ $# -gt 0 ]; do
      tool="$1"
      shift
      args='{}'
      shown=""
      while [ $# -gt 0 ]; do
        case "$1" in
          *=*)
            args="$(printf '%s' "$args" | jq -c --arg k "${1%%=*}" --arg v "${1#*=}" '. + {($k): $v}')"
            shown="$shown $1"
            shift
            ;;
          *) break ;;
        esac
      done
      echo "> $tool$shown"
      jq -cn --arg tool "$tool" --argjson args "$args" --argjson id "$n" \
        '{jsonrpc: "2.0", id: $id, method: "tools/call", params: {name: $tool, arguments: $args}}' > "$HEADERS.body"
      post "$(cat "$HEADERS.body")" |
        jq -r 'if .error then "error: " + .error.message
               else ([.result.content[]?.text] | join("\n")) + (if .result.isError then "  [tool error]" else "" end) end'
      rm -f "$HEADERS.body"
      n=$((n + 1))
    done
    ;;
  *)
    echo "Usage: mcp-call.sh list | call TOOL [key=value ...] [TOOL [key=value ...] ...]" >&2
    exit 2
    ;;
esac
