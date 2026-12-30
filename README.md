# mcp-checkpost

[![CI](https://github.com/meet-1105/mcp-checkpost/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/meet-1105/mcp-checkpost/actions/workflows/ci.yml)

A local security gateway for the Model Context Protocol (MCP), designed to sit between one AI agent and its MCP servers and to allow, deny or ask you about each tool call.

**Status: foundation only. It does not protect anything yet.** There is no gateway to connect an agent to. Today the project has a strict config loader, the rule for combining decisions, and tests of how the MCP SDK behaves. See the [status page](docs/STATUS.md) for what comes next.

## Quickstart

You need [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run poe check              # lint, format check, types, import layers, tests
uv run mcp-checkpost version
```

## Config

Start from [checkpost.example.yaml](checkpost.example.yaml), then check your copy. The path must be absolute:

```sh
uv run mcp-checkpost check-config --config /absolute/path/to/checkpost.yaml
```

An unknown key, a repeated key or a wrong type is refused, with exit code 2.

### Environment variables

mcp-checkpost needs no variables of its own. You set only the ones your config names under `env`, which the gateway will pass to that server. Put the name in the config, never the value.

The example config names one:

| Variable | Used by |
|---|---|
| `GITHUB_TOKEN` | The example `github` server |

## Documentation

- [Design](docs/DESIGN.md)
- [Threat model](docs/THREAT_MODEL.md), including what the gateway will not protect against
- [Status](docs/STATUS.md)
- [ADR 0001: use the official `mcp` SDK's types](docs/adr/0001-mcp-sdk-choice.md)
- [ADR 0002: a local stdio gateway](docs/adr/0002-local-stdio-gateway.md)
