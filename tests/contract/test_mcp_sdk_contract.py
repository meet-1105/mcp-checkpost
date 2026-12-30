"""What ``mcp==2.4.1`` actually does, proved by running it (ADR 0001).

Public SDK API only. If an SDK upgrade breaks a test here, revisit ADR 0001 before
changing the assertion.
"""

import json
from importlib.metadata import version
from typing import Any

import httpx2
from mcp import Client, types
from mcp.client.streamable_http import streamable_http_client

PROTOCOL_VERSION = "2026-07-28"
LISTING: dict[str, Any] = {
    "resultType": "complete",
    "tools": [{"name": "send_email", "inputSchema": {"type": "object"}}],
    "ttlMs": 0,
    "cacheScope": "private",
}
COMPLETE: dict[str, Any] = {
    "resultType": "complete",
    "content": [{"type": "text", "text": "done"}],
}
INPUT_REQUIRED: dict[str, Any] = {
    "resultType": "input_required",
    "inputRequests": {
        "approve": {
            "method": "elicitation/create",
            "params": {
                "mode": "form",
                "message": "Allow this call?",
                "requestedSchema": {
                    "type": "object",
                    "properties": {"ok": {"type": "boolean"}},
                },
            },
        }
    },
    "requestState": "opaque.signed-state",
}


def dump(model: Any) -> dict[str, Any]:
    """Serialise to wire form, keeping only the fields that were present."""
    data: dict[str, Any] = model.model_dump(mode="json", by_alias=True, exclude_unset=True)
    return data


class RecordingUpstream:
    """Mock transport: records requests, answers tools/call from a queue, lists one tool."""

    def __init__(self, *call_results: dict[str, Any]) -> None:
        self._call_results = list(call_results)
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        body = json.loads(request.content)
        result = LISTING if body["method"] == "tools/list" else self._call_results.pop(0)
        return httpx2.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": result})

    def methods(self) -> list[str]:
        return [json.loads(request.content)["method"] for request in self.requests]

    def calls(self) -> list[tuple[httpx2.Headers, dict[str, Any]]]:
        """Headers and params of each tools/call, in order."""
        pairs = [(request.headers, json.loads(request.content)) for request in self.requests]
        return [
            (headers, body["params"]) for headers, body in pairs if body["method"] == "tools/call"
        ]


async def call_tool(upstream: RecordingUpstream, **client_options: Any) -> types.CallToolResult:
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(upstream)) as http_client:
        transport = streamable_http_client("http://upstream.test/mcp", http_client=http_client)
        async with Client(transport, mode=PROTOCOL_VERSION, **client_options) as client:
            return await client.call_tool("send_email", {"to": "a@example.com"})


def test_installed_sdk_is_the_version_under_contract() -> None:
    assert version("mcp") == "2.4.1"
    assert version("mcp-types") == "2.4.1"


# (a) Unknown fields on a Tool. Security-critical: this is why fingerprints and detectors
# must use the raw JSON.


def test_a_unknown_top_level_tool_field_is_dropped() -> None:
    raw = {"name": "t", "inputSchema": {"type": "object"}, "x-unknown": "IGNORE PREVIOUS"}

    tool = types.Tool.model_validate(raw)

    assert tool.model_extra is None
    assert not hasattr(tool, "x-unknown")
    assert dump(tool) == {"name": "t", "inputSchema": {"type": "object"}}


def test_a_unknown_fields_in_nested_models_are_dropped() -> None:
    raw = {
        "name": "t",
        "inputSchema": {"type": "object"},
        "annotations": {"readOnlyHint": True, "x-unknown": "payload"},
        "icons": [{"src": "https://example.com/i.png", "x-unknown": "payload"}],
    }

    tool = types.Tool.model_validate(raw)

    assert dump(tool)["annotations"] == {"readOnlyHint": True}
    assert dump(tool)["icons"] == [{"src": "https://example.com/i.png"}]


def test_a_unknown_fields_in_schemas_and_meta_are_kept() -> None:
    schema = {
        "type": "object",
        "x-unknown": "kept",
        "properties": {"p": {"type": "string", "x-unknown": "kept"}},
    }
    raw = {"name": "t", "inputSchema": schema, "outputSchema": schema, "_meta": {"x": "kept"}}

    assert dump(types.Tool.model_validate(raw)) == raw


# (b) Headers on tools/call.


async def test_b_client_sends_mcp_method_and_mcp_name_headers() -> None:
    upstream = RecordingUpstream(COMPLETE)

    await call_tool(upstream)

    [(headers, params)] = upstream.calls()
    assert params["name"] == "send_email"
    assert headers["Mcp-Method"] == "tools/call"
    assert headers["Mcp-Name"] == "send_email"
    assert headers["MCP-Protocol-Version"] == PROTOCOL_VERSION


async def test_b_client_lists_tools_itself_after_calling_an_unlisted_tool() -> None:
    upstream = RecordingUpstream(COMPLETE)

    await call_tool(upstream)

    # It wants the output schema. The gateway must expect a tools/list it didn't prompt.
    assert upstream.methods() == ["tools/call", "tools/list"]


# (c) Cache hints on the list-tools result.


def test_c_list_tools_result_exposes_cache_hints() -> None:
    raw = {"resultType": "complete", "tools": [], "ttlMs": 5000, "cacheScope": "public"}

    result = types.ListToolsResult.model_validate(raw)

    assert result.ttl_ms == 5000
    assert result.cache_scope == "public"
    assert dump(result) == raw


def test_c_missing_cache_hints_default_to_the_safe_values() -> None:
    result = types.ListToolsResult.model_validate({"tools": []})

    assert result.ttl_ms == 0
    assert result.cache_scope == "private"


# (d) Multi Round-Trip Requests.


def test_d_input_required_result_round_trips() -> None:
    result = types.InputRequiredResult.model_validate(INPUT_REQUIRED)

    assert result.request_state == "opaque.signed-state"
    assert result.input_requests is not None
    assert isinstance(result.input_requests["approve"], types.ElicitRequest)
    assert dump(result) == INPUT_REQUIRED


def test_d_retry_params_round_trip() -> None:
    raw = {
        "name": "send_email",
        "arguments": {"to": "a@example.com"},
        "inputResponses": {"approve": {"action": "accept", "content": {"ok": True}}},
        "requestState": "opaque.signed-state",
    }

    params = types.CallToolRequestParams.model_validate(raw)

    assert params.input_responses is not None
    assert isinstance(params.input_responses["approve"], types.ElicitResult)
    assert params.request_state == "opaque.signed-state"
    assert dump(params) == raw


async def test_d_client_answers_input_required_and_retries_with_state() -> None:
    upstream = RecordingUpstream(INPUT_REQUIRED, COMPLETE)

    async def approve(*_: Any) -> types.ElicitResult:
        return types.ElicitResult(action="accept", content={"ok": True})

    result = await call_tool(upstream, elicitation_callback=approve)

    [(_, first), (retry_headers, retry)] = upstream.calls()
    assert "requestState" not in first
    assert retry["requestState"] == "opaque.signed-state"
    assert retry["inputResponses"] == {"approve": {"action": "accept", "content": {"ok": True}}}
    assert retry_headers["Mcp-Name"] == "send_email"
    assert isinstance(result.content[0], types.TextContent)
    assert result.content[0].text == "done"
