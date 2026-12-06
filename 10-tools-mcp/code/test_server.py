"""test_server.py - what the ticket server of lesson 10 must keep doing.

Standard library only, like the server:
    python3 -m unittest discover -s 10-tools-mcp/code
"""

from __future__ import annotations

import json
import os
import threading
import unittest
import urllib.error
import urllib.request

# The server reads its tokens when it is imported, and refuses to start without them.
os.environ["HELPDESK_READ_TOKEN"] = "test-read"
os.environ["HELPDESK_WRITE_TOKEN"] = "test-write"

import server  # noqa: E402


class TicketServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.httpd = server.Server(("127.0.0.1", 0), server.Handler)
        cls.url = f"http://127.0.0.1:{cls.httpd.server_address[1]}/mcp"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self) -> None:
        for ticket in server.TICKETS.values():
            ticket["status"] = "open"

    def post(self, message: dict, token: str | None = "test-read") -> tuple[int, dict | None]:
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        request = urllib.request.Request(self.url, json.dumps(message).encode(), headers)
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                body = response.read()
                return response.status, json.loads(body) if body else None
        except urllib.error.HTTPError as error:
            return error.code, None

    def call(self, tool: str, token: str, **arguments: str) -> dict:
        status, reply = self.post(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
             "params": {"name": tool, "arguments": arguments}},
            token,
        )
        self.assertEqual(status, 200)
        return reply["result"]

    def test_no_token_is_refused(self) -> None:
        status, _ = self.post({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, token=None)
        self.assertEqual(status, 401)

    def test_unknown_token_is_refused(self) -> None:
        status, _ = self.post({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, token="guess")
        self.assertEqual(status, 401)

    def test_initialize_answers_with_the_version_asked(self) -> None:
        status, reply = self.post(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18"}}
        )
        self.assertEqual(status, 200)
        self.assertEqual(reply["result"]["protocolVersion"], "2025-06-18")
        self.assertIn("tools", reply["result"]["capabilities"])

    def test_a_notification_gets_no_body(self) -> None:
        status, reply = self.post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertEqual(status, 202)
        self.assertIsNone(reply)

    def test_the_three_tools_are_listed(self) -> None:
        _, reply = self.post({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        names = sorted(tool["name"] for tool in reply["result"]["tools"])
        self.assertEqual(names, ["close_ticket", "get_ticket", "list_tickets"])

    def test_the_read_token_can_read(self) -> None:
        result = self.call("list_tickets", "test-read")
        self.assertFalse(result["isError"])
        self.assertIn("T-101 [open]", result["content"][0]["text"])
        result = self.call("get_ticket", "test-read", id="T-102")
        self.assertEqual(json.loads(result["content"][0]["text"])["id"], "T-102")

    def test_the_read_token_cannot_close(self) -> None:
        result = self.call("close_ticket", "test-read", id="T-101")
        self.assertTrue(result["isError"])
        self.assertEqual(server.TICKETS["T-101"]["status"], "open")

    def test_the_write_token_can_close(self) -> None:
        result = self.call("close_ticket", "test-write", id="T-101")
        self.assertFalse(result["isError"])
        self.assertEqual(server.TICKETS["T-101"]["status"], "closed")
        self.assertEqual(server.TICKETS["T-102"]["status"], "open")

    def test_an_unknown_ticket_is_an_error(self) -> None:
        self.assertTrue(self.call("get_ticket", "test-read", id="T-999")["isError"])
        self.assertTrue(self.call("close_ticket", "test-write", id="T-999")["isError"])

    def test_an_unknown_tool_is_an_error(self) -> None:
        self.assertTrue(self.call("delete_everything", "test-write")["isError"])

    def test_an_unknown_method_is_a_json_rpc_error(self) -> None:
        status, reply = self.post({"jsonrpc": "2.0", "id": 7, "method": "resources/list"})
        self.assertEqual(status, 200)
        self.assertEqual(reply["error"]["code"], -32601)
        self.assertEqual(reply["id"], 7)


if __name__ == "__main__":
    unittest.main()
