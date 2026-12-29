# mcp-bastion

[![CI](https://github.com/meet-1105/mcp-bastion/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/meet-1105/mcp-bastion/actions/workflows/ci.yml)

A stateless security gateway for the Model Context Protocol (spec `2026-07-28`), designed to sit between MCP clients and the servers they call. MCP clients trust whatever tool metadata a server sends. mcp-bastion is being built to check it.

**Status: M0.** This is the project scaffold: tooling, CI and a local stack. The gateway serves `/healthz` and nothing else yet. It does not proxy or protect any traffic. Planned work is in the [roadmap](docs/ROADMAP.md).

## Quickstart

You need [uv](https://docs.astral.sh/uv/). Docker is only needed for the local stack.

```sh
uv sync
uv run poe check        # lint, format check, types, import layers, tests
uv run bastion version
```

Run the local stack (gateway, Postgres with pgvector, Redis, Jaeger):

```sh
uv run poe up
curl http://localhost:8080/healthz
uv run poe down
```

Jaeger's UI is at <http://localhost:16686>. The gateway doesn't send traces yet.

## Documentation

- [Design](docs/DESIGN.md)
- [Roadmap](docs/ROADMAP.md)
- [ADR 0001: use the official `mcp` SDK's types](docs/adr/0001-mcp-sdk-choice.md)
