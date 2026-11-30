# ADR 0001: Use the official `mcp` SDK's types for protocol 2026-07-28

- **Status:** Proposed. The findings come from searching the SDK source and
  release notes; nothing has been run. Pending contract tests in M0.
- **Date:** 2026-11-29
- **Resolves:** DESIGN.md §11, open question 1

## Context

mcp-bastion targets MCP spec `2026-07-28` only (DESIGN.md §2). The gateway needs
typed models and behaviour for:

1. the stateless core (no `initialize` handshake; `server/discover`),
2. Multi Round-Trip Requests (`InputRequiredResult`, `inputRequests` /
   `inputResponses`, `requestState`),
3. `CacheableResult` (`ttlMs`, `cacheScope`) for the `tools/list` cache,
4. the `Mcp-Method` / `Mcp-Name` headers and the `HeaderMismatch` (-32020) error.

The alternative to the SDK is generating our own pydantic models from the
spec's `schema.json`.

### Findings (checked 2026-11-29 against PyPI and the published wheels)

- **Latest release:** `mcp` 2.3.0 (2026-10-02). The types ship as a separate
  distribution, `mcp-types` (imported as `mcp_types`), which `mcp` pins
  exactly (`mcp-types==2.3.0`). `mcp.types` is a permanent alias.
- **2.x speaks 2026-07-28.** v2.0.0 (2026-07-28) was the first stable release
  supporting it, and it still serves 2025-era clients. 1.x is in
  security-fix-only maintenance.
- **Stateless core:** supported. `DiscoverRequest` (`server/discover`) is in
  `mcp_types`; the server has a separate "modern" Streamable HTTP path that
  needs no session.
- **MRTR:** supported. `mcp_types.InputRequiredResult` (`input_requests`,
  `request_state`; it checks that at least one is set),
  `InputResponseRequestParams` (the base of `CallToolRequestParams`,
  `ReadResourceRequestParams` and `GetPromptRequestParams`), and a server-side
  `RequestStateCodec` protocol with an AES-GCM implementation in
  `mcp.server.request_state`.
- **CacheableResult:** supported. `mcp_types.CacheableResult` has `ttl_ms`
  (`ge=0`, default 0) and `cache_scope` (`"public" | "private"`, default
  `"private"`), and they serialise as `ttlMs` / `cacheScope`. The client has a
  cache layer that honours these hints.
- **Headers:** supported. The client sets `Mcp-Method` / `Mcp-Name`, and
  `mcp.shared.inbound` checks headers against the body and rejects mismatches
  with `mcp_types.jsonrpc.HEADER_MISMATCH = -32020` (HTTP 400). The SDK also
  supports `Mcp-Param-*` headers through the `x-mcp-header` schema annotation.
- **Watch-outs:**
  - The wire models for each version live in private modules
    (`mcp_types._v2026_07_28`). Only the top-level `mcp_types` names are public.
  - `mcp` 2.x depends on `httpx2`, not `httpx`. Both get installed. Our own
    upstream client uses `httpx`, as DESIGN.md §8 says.
  - The header validator in `mcp.shared.inbound` is internal to the SDK's
    server, not a documented API.

## Decision

1. **Use the SDK's types.** Depend on `mcp==2.3.0` and its matching
   `mcp-types==2.3.0`, pinned exactly. We do not generate our own models from
   `schema.json`.
2. **Import only public names**: `mcp_types.*` and `mcp_types.jsonrpc.*`.
   Never import `mcp_types._v*`.
3. **Keep the SDK out of the domain layer.** `domain/` defines its own value
   objects (tool definition, fingerprint input, decision). Code in
   `infrastructure/` and `interfaces/` translates between `mcp_types` and the
   domain. This keeps the domain free of a fast-moving outside library and
   keeps the import-linter contracts simple.
4. **Write our own transport guard.** The `Mcp-Method` / `Mcp-Name` ↔ body
   check is a core security control. It must give rule IDs and evidence
   (DESIGN.md §2), so we don't rely on an internal SDK function for it. We
   reuse the SDK's constant (`HEADER_MISMATCH`) and test that our guard
   agrees with the SDK's validator.
5. **Use the SDK in tests and the benchmark**: `MCPServer` for test upstreams
   and attack servers, and `Client` as a real 2026-07-28 client.

## Consequences

- No codegen pipeline to maintain. Fixes to the spec types come with SDK
  upgrades.
- Each SDK upgrade must be deliberate. Bump `mcp` and `mcp-types` together
  (`mcp` pins `mcp-types` exactly anyway), read the "Behaviour changes"
  section of the release notes, and run the full suite. The SDK has changed
  behaviour in minor releases (2.1, 2.2, 2.3).
- The translation layer is a small amount of extra code, but SDK changes can
  only affect `infrastructure/` and `interfaces/`.
- Two HTTP client libraries (`httpx`, `httpx2`) are installed. This is
  acceptable. We can revisit it if we ever drive upstreams through the SDK's
  `Client`.
- Still open (DESIGN.md §11 Q2): whether Claude and Cursor send MRTR
  input-response capabilities today. The SDK supports MRTR, but the
  out-of-band approval fallback is still required until that is checked in M4.
