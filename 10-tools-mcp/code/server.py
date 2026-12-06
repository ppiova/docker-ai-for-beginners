"""server.py - a small MCP server for the HelpDesk tickets, standard library only.

MCP over HTTP is JSON-RPC: the client POSTs one message and gets one JSON answer.
This server keeps that visible. It has three tools and two tokens:

  list_tickets, get_ticket   need any valid token
  close_ticket               needs the read-write token

It never learns who is calling. It only sees which token came with the request,
and that is the point of the lesson.
"""

from __future__ import annotations

import hmac
import json
import os
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PROTOCOL_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
DATA_FILE = Path(__file__).with_name("tickets.json")


def _required(name: str) -> str:
    """Fail closed: with no token configured the server does not start."""
    value = os.environ.get(name, "")
    if not value:
        sys.exit(f"{name} is not set. Refusing to start without it.")
    return value


TOKENS = {
    _required("HELPDESK_READ_TOKEN"): "read-only",
    _required("HELPDESK_WRITE_TOKEN"): "read-write",
}
TICKETS = {t["id"]: t for t in json.loads(DATA_FILE.read_text(encoding="utf-8"))}

TOOLS = [
    {
        "name": "list_tickets",
        "description": "List the helpdesk tickets: id, status and title.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_ticket",
        "description": "Read one helpdesk ticket, with the customer's message.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "Ticket id, like T-101"}},
            "required": ["id"],
        },
    },
    {
        "name": "close_ticket",
        "description": "Close one helpdesk ticket. This changes data.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "Ticket id, like T-101"}},
            "required": ["id"],
        },
    },
]


def role_for(header: str) -> str | None:
    """Return the role of the bearer token, or None when it is not one of ours."""
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer":
        return None
    for known, role in TOKENS.items():
        if hmac.compare_digest(token.strip(), known):
            return role
    return None


def log(role: str, what: str, outcome: str) -> None:
    now = datetime.now(timezone.utc).strftime("%H:%M:%S")
    print(f"{now} token={role:<10} {what:<24} {outcome}", flush=True)


def call_tool(role: str, name: str, args: dict) -> tuple[str, bool]:
    """Run one tool. Return (text, is_error)."""
    if name == "list_tickets":
        lines = [f"{t['id']} [{t['status']}] {t['title']}" for t in TICKETS.values()]
        return "\n".join(lines), False
    ticket = TICKETS.get(str(args.get("id", "")))
    if name in ("get_ticket", "close_ticket") and ticket is None:
        return f"No ticket with id {args.get('id')!r}.", True
    if name == "get_ticket":
        return json.dumps(ticket, indent=2), False
    if name == "close_ticket":
        if role != "read-write":
            return "Refused: this token can read tickets, not close them.", True
        ticket["status"] = "closed"
        return f"Ticket {ticket['id']} is now closed.", False
    return f"Unknown tool {name!r}.", True


def answer(role: str, msg: dict) -> dict | None:
    """Answer one JSON-RPC message. Notifications get no answer."""
    method, params = msg.get("method"), msg.get("params") or {}
    if "id" not in msg:
        return None
    if method == "initialize":
        asked = params.get("protocolVersion")
        result = {
            "protocolVersion": asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "helpdesk-tickets", "version": "0.1.0"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        log(role, "tools/list", "ok")
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name = str(params.get("name"))
        text, is_error = call_tool(role, name, params.get("arguments") or {})
        log(role, name, "refused" if is_error else "ok")
        result = {"content": [{"type": "text", "text": text}], "isError": is_error}
    else:
        return {"jsonrpc": "2.0", "id": msg["id"],
                "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": msg["id"], "result": result}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, status: int, body: bytes = b"", headers: dict | None = None) -> None:
        self.send_response(status)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        if self.path.rstrip("/") != "/mcp":
            return self._send(404)
        role = role_for(self.headers.get("Authorization", ""))
        if role is None:
            log("none", "request", "401 no valid token")
            return self._send(401, b"A valid bearer token is required.\n",
                              {"WWW-Authenticate": "Bearer", "Content-Type": "text/plain"})
        try:
            msg = json.loads(raw)
        except ValueError:
            return self._send(400, b"Not JSON.\n", {"Content-Type": "text/plain"})
        reply = answer(role, msg) if isinstance(msg, dict) else None
        if reply is None:
            return self._send(202)
        self._send(200, json.dumps(reply).encode(), {"Content-Type": "application/json"})

    def do_GET(self) -> None:
        # No server-to-client stream: this server only answers requests.
        self._send(405 if self.path.rstrip("/") == "/mcp" else 404, headers={"Allow": "POST"})

    do_DELETE = do_GET

    def log_message(self, *args) -> None:  # keep the log to our own lines
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address) -> None:
        # A client that hangs up early is not worth a traceback in the lab log.
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    print(f"helpdesk-tickets MCP server on port {port}, {len(TICKETS)} tickets", flush=True)
    Server(("0.0.0.0", port), Handler).serve_forever()
