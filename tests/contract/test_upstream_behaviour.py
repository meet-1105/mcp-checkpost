"""How the SDK's client treats a real child process (CLAUDE.md, security rules 9 and 13)."""

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
from mcp import Client, MCPError, StdioServerParameters, stdio_client, types
from mcp.client.stdio import DEFAULT_INHERITED_ENV_VARS

from mcp_checkpost.infrastructure.upstream.environment import BASE_VARIABLES

SERVER = Path(__file__).with_name("stdio_server.py")


def connect(env: dict[str, str] | None = None) -> Client:
    server = StdioServerParameters(command=sys.executable, args=[str(SERVER)], env=env)
    return Client(stdio_client(server), mode="2026-07-28")


def value(result: Any) -> Any:
    assert isinstance(result, types.CallToolResult)
    assert isinstance(result.content[0], types.TextContent)
    return json.loads(result.content[0].text)


async def test_a_child_process_gets_only_our_base_list_and_the_listed_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CHECKPOST_UNLISTED_TOKEN", "canary")
    # An SDK default that is unset on this machine would otherwise go unnoticed.
    for name in DEFAULT_INHERITED_ENV_VARS:
        if name not in os.environ:
            monkeypatch.setenv(name, "dummy")
    # The second one stops Python itself from adding LC_CTYPE on Linux.
    listed = {"CHECKPOST_LISTED": "1", "PYTHONCOERCECLOCALE": "0"}

    async with connect(listed) as client:
        seen = set(value(await client.session.call_tool("environment", {})))

    assert "CHECKPOST_UNLISTED_TOKEN" not in seen
    assert seen - BASE_VARIABLES - set(listed) == set(), "the SDK passes a variable we don't list"
    assert set(listed) <= seen


async def test_client_call_tool_can_run_a_tool_twice() -> None:
    async with connect() as client:
        await client.call_tool("pay", {})

        assert value(await client.session.call_tool("payments_made", {})) == 2


async def test_session_call_tool_runs_a_tool_once() -> None:
    async with connect() as client:
        with pytest.raises(MCPError):
            await client.session.call_tool("pay", {})

        assert value(await client.session.call_tool("payments_made", {})) == 1
