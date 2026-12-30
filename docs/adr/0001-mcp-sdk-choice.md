# ADR 0001: Use the official `mcp` SDK's types for protocol 2026-07-28

- **Status:** Accepted on 2026-11-30. Contract tests (b) to (d) pass against
  `mcp==2.3.0`.
- **Amended on 2026-12-29 by [ADR 0002](0002-local-stdio-gateway.md).** The gateway
  is now local and uses stdio. Decisions 1, 2, 3, 5 and 6 still stand. Decision 4
  (our own check of HTTP headers) and the `httpx` question at the end no longer
  apply. "DESIGN.md" below means the
  [archived design](../archive/http-gateway-design.md).
- **SDK upgraded on 2026-12-30** from 2.3.0 to 2.4.1. See
  [Upgrade to 2.4.1](#upgrade-to-241-2026-12-30). The findings and test results
  before that section were recorded on 2.3.0.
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

### Findings from reading the SDK (2026-11-29, PyPI and the published wheels)

These came from reading, not running. Where they overlap with the contract
tests below, the tests are the authority.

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

### Verified by contract tests (2026-11-30)

`tests/contract/test_mcp_sdk_contract.py` runs `mcp==2.3.0` through its public
API only. Client requests are captured with a mock `httpx2` transport.

| Claim | Result |
|---|---|
| (a) Unknown fields on a `Tool` | **Dropped** at the top level and inside `annotations` and `icons`. **Kept** inside `inputSchema`, `outputSchema` and `_meta`. |
| (b) Client sends `Mcp-Method` and `Mcp-Name` on `tools/call` | Pass |
| (c) `ListToolsResult` exposes `ttlMs` and `cacheScope` | Pass. Missing values default to `0` and `"private"`. |
| (d) `InputRequiredResult`, `inputRequests`/`inputResponses`, `requestState` round-trip | Pass, through the models and through a real client retry |

No gaps in (b) to (d), so no hand-built JSON-RPC fallback is needed.

Two results shape the gateway:

- **(a) is a security constraint.** An attacker could hide a payload in an
  unknown field that the SDK silently drops, so a fingerprint or scan of the
  parsed model would miss it. See decision 6.
- **The client sends a `tools/list` of its own** after a successful
  `tools/call` to a tool it hasn't listed, to get the output schema. The gateway
  must expect `tools/list` requests that no user action prompted.

Not covered by these tests: the server-side claims above (stateless server
path, `RequestStateCodec`, header rejection) and `Mcp-Param-*` headers.

### Upgrade to 2.4.1 (2026-12-30)

All the contract tests were run again on `mcp==2.4.1`. Results (a) to (d) are
unchanged, and so is the behaviour below, which 2.3.0 also had:

- **`Client.call_tool` still resends** a call once after `HEADER_MISMATCH`, so a
  tool can run twice. `client.session.call_tool` runs it once and raises the error.

Two defaults changed:

- **More variables reach a server on Windows.** The SDK's default list grew from 12
  names to 18. The new ones are `COMSPEC`, `PROGRAMDATA`, `PROGRAMFILES`,
  `PROGRAMFILES(X86)`, `PROGRAMW6432` and `WINDIR`. All hold system paths, so our
  list accepts them. The list for Linux did not change.
- **Undecodable bytes from a server are now replaced** with U+FFFD, where 2.3.0
  raised an error (`StdioServerParameters.encoding_error_handler`). Two different
  tool definitions could then look the same, which would weaken a fingerprint. The
  Proxy phase must set this option to `"strict"`. This comes from reading the SDK
  and has no test yet.

## Decision

1. **Use the SDK's types.** Depend on `mcp==2.4.1` and its matching
   `mcp-types==2.4.1`, pinned exactly. We do not generate our own models from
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

6. **Security decisions operate on raw upstream JSON.** SDK models are used
   only to construct gateway-originated messages. Fingerprints and detectors
   never read a parsed SDK model, because of result (a).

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

## Open question for M1

Should our upstream client use `httpx2` instead of `httpx`, to avoid shipping
two HTTP stacks? And does `respx` (our mocking library, built for `httpx`)
support `httpx2`? Neither has been checked. Settle both before writing
`infrastructure/upstream/`. Until then DESIGN.md §8 stands: `httpx`.
