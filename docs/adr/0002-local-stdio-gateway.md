# ADR 0002: A local stdio gateway instead of a hosted HTTP one

- **Status:** Accepted on 2026-12-29
- **Replaces:** the [HTTP gateway design](../archive/http-gateway-design.md), kept as a possible v2
- **Amends:** [ADR 0001](0001-mcp-sdk-choice.md)

## Context

The first design was a stateless, multi-tenant HTTP gateway on Postgres and Redis. The [audit](../AUDIT.md) found that only its scaffold existed, and that the project's rules now described a different product: a local gateway for one agent. The two had to be reconciled before building either.

## Decision

v1 is a local gateway. The MCP client starts it over stdio, and it starts the MCP servers as child processes. Policy is a YAML file, pins are a JSON file, and the audit log is SQLite through the standard library. The project is renamed from mcp-bastion to mcp-checkpost.

## Reasons

- **It fits the use.** The goal is to protect one developer using one agent on one machine.
- **Clients already work this way.** Claude Code and Cursor start stdio servers themselves.
- **Less to run and less to attack.** There is no database server, container, open port or login system.
- **Nothing is lost by changing now.** No gateway code had been written.

## What we give up

- Remote and HTTP MCP servers.
- Several users or tenants, and running several copies behind a load balancer.
- Central audit, administration and tracing.
- Approval outside the client. A client that cannot ask the person gets a denial.
- **Isolation from the user's account.** A hosted gateway is out of the agent's reach. A local one runs as the same user, so an agent with a shell can edit its files. The [threat model](../THREAT_MODEL.md) states this limit.

## Consequences

- FastAPI, SQLAlchemy, Alembic, Redis, OpenTelemetry and the Docker files are removed.
- The checks on HTTP headers are no longer needed. The raw-JSON rule still is.
- The `domain` and `application` layers stay independent of the transport, so a v2 could reuse them.
