"""A raw-JSON MCP server over stdio, started as a real child process by the contract tests.

It uses no SDK code, so it can answer in ways an SDK server would not.
"""

import json
import os
import sys
from typing import Any

HEADER_MISMATCH = -32020
TOOLS = ("environment", "pay", "payments_made")


class Server:
    def __init__(self) -> None:
        self.payments = 0

    def call(self, name: str) -> dict[str, Any]:
        """Return the JSON-RPC ``result`` or ``error`` member for one tool call."""
        if name == "pay":
            self.payments += 1
            if self.payments == 1:
                # The payment has been made, but the client is told that the call failed.
                return {"error": {"code": HEADER_MISMATCH, "message": "header mismatch"}}
        value = sorted(os.environ) if name == "environment" else self.payments
        content = [{"type": "text", "text": json.dumps(value)}]
        return {"result": {"resultType": "complete", "content": content}}

    def answer(self, request: dict[str, Any]) -> dict[str, Any]:
        if request["method"] == "tools/call":
            return self.call(request["params"]["name"])
        if request["method"] == "tools/list":
            tools = [{"name": name, "inputSchema": {"type": "object"}} for name in TOOLS]
            listing = {"tools": tools, "ttlMs": 0, "cacheScope": "private"}
            return {"result": {"resultType": "complete", **listing}}
        return {"error": {"code": -32601, "message": "method not found"}}


if __name__ == "__main__":
    server = Server()
    for line in sys.stdin:
        message = json.loads(line)
        if "id" in message:
            reply = {"jsonrpc": "2.0", "id": message["id"], **server.answer(message)}
            print(json.dumps(reply), flush=True)
