# Audit, 2026-12-29

This audits the working tree on `chore/m0-scaffold` against the 113-line `CLAUDE.md` saved at 19:57 that day. That version added the "Project rules" section, including the 13 security rules. No source, test or config file was changed.

**The repo is a tested scaffold with no gateway in it.** The app has a health check and a version command. No tool call can enter, so nothing is forwarded, checked or logged.

## Phase status

| Phase | Status | Evidence |
|---|---|---|
| Scaffold (ROADMAP M0) | Partly done | Lint, types, layers and 17 tests pass. CI has never run on this code, and the compose stack was not verified. |
| Proxy | Not started | `POST /mcp/github` returns 404. There is no upstream client and no with/without comparison test. |
| Policy and audit log | Not started | `Policy` is an empty class (`domain/policy.py:14`). There are no allow, deny or bypass tests, no tables and no migrations. |
| Pinning and inspection | Not started | `ToolDefinition`, `Fingerprint` and `InspectToolList` are empty classes. `infrastructure/detectors/` holds only a docstring. |
| Approval | Not started | `infrastructure/signing.py` is one docstring. The contract tests show the SDK supports approvals, not that this project does. |
| Data flow | Not started | No code, and neither DESIGN.md nor ROADMAP.md mentions it. |
| Hardening, benchmark, release | Partly done, tooling only | See [the list below](#hardening-benchmark-and-release). There is no hardening code and no benchmark. |

## The five most serious problems

1. **Nothing protects a tool call.** None of the 13 security rules is built. The application layer is four empty classes, and the security modules in the infrastructure layer are docstrings.
2. **The documents describe two different products.** The new part of CLAUDE.md describes a local stdio gateway using SQLite, with HTTP hosting and multi-tenancy out of scope. DESIGN.md, ROADMAP.md, ADR 0001 and the code describe a stateless, multi-tenant HTTP gateway using Postgres and Redis. CLAUDE.md line 3 still calls DESIGN.md the source of truth. See [conflicts](#conflicts-between-the-documents).
3. **Used in the obvious way, the SDK breaks three rules.** All three were reproduced on `mcp==2.3.0`:
   - `mcp.Client.call_tool` can run a tool twice (rule 13).
   - `mcp.Client` drops unknown fields, so hidden text is lost before a scan (HARD RULE).
   - `stdio_client` passes 12 unlisted environment variables to the server on Windows (rule 9).
4. **DESIGN.md would break rules if built as written.** It plans a `bastion approve` command (rule 8), hides unlisted tools instead of asking (rule 3), has no data-flow step (rule 2), and shows a path policy that `../` gets past (rule 6).
5. **The work is uncommitted, and green checks say little about security.** Git has one commit, containing only the design doc and ADR 0001, so the scaffold exists only on this machine. The 100% coverage figure covers 51 statements, mostly empty classes. 11 of the 17 tests exercise the SDK, not this project.

## 1. Repo map

### Entry points

| Entry point | Where | What it does today |
|---|---|---|
| HTTP app | `deploy/Dockerfile:29` runs `create_app` (`src/mcp_bastion/interfaces/http/app.py:6`) | `GET /healthz`, plus FastAPI's default `/docs`, `/redoc` and `/openapi.json` |
| `bastion` command | `pyproject.toml:26` → `src/mcp_bastion/interfaces/cli/main.py:7` | `bastion version` |
| Alembic | `alembic.ini` → `src/mcp_bastion/infrastructure/db/migrations/env.py:46` | Runs, but there are no migrations |

There is no stdio entry point.

### How one tool call travels today

1. uvicorn starts the app factory: `deploy/Dockerfile:29`.
2. `create_app` builds a bare FastAPI app: `interfaces/http/app.py:8`.
3. The only project route is `GET /healthz`: `interfaces/http/app.py:10`.
4. A `tools/call` matches no route and gets a 404. Nothing is forwarded or logged as an audit record.

```
POST /mcp/github 404 {"detail":"Not Found"}
POST /mcp 404 {"detail":"Not Found"}
```

`application/authorize_tool_call.py:4`, where the decision would be made, has no methods and is never called.

### Dependencies

| Used by code in `src/` | Declared but never imported | Imported only by tests |
|---|---|---|
| fastapi, typer, pydantic, pydantic-settings, sqlalchemy, alembic | redis, structlog, opentelemetry-sdk, opentelemetry-exporter-otlp, hypothesis, respx | mcp, httpx, httpx2 |

- uvicorn and asyncpg are used without an import: by the Dockerfile and by the database URL.
- Policy is meant to be YAML, but PyYAML is only present indirectly, through uvicorn, poethepoet and pre-commit.

### Claims that did not hold up

| Claim | Finding |
|---|---|
| README.md:7: the gateway serves `/healthz` "and nothing else" | It also serves `/docs`, `/redoc` and `/openapi.json`. |
| CLAUDE.md:13: layers are "enforced by import-linter" | Partly. It catches `httpx` or `mcp_bastion.config` in `domain`. It does not catch `socket`, `sqlite3`, `subprocess` or `asyncpg` there, or `mcp.shared.*` in `infrastructure`. Tested by adding those imports to a scratch copy. |
| CLAUDE.md:79: "full type hints" | mypy requires them only in `domain` and `application` (`pyproject.toml:80`). |
| Docstrings in `signing.py`, `telemetry.py`, `detectors/`, `cache/` and `upstream/` | They describe code that does not exist. |

These held up: the contract-test results in ADR 0001, the `.env.example` settings, and README's statement that nothing is proxied or protected.

## 2. Setup and checks

`.venv` already existed and matched `uv.lock`, so nothing was installed into it. Windows 11, uv 0.13.10, Python 3.12.16.

| Command | Result |
|---|---|
| `uv lock --check` | Pass, 101 packages |
| `uv sync --locked --dry-run` | "Would make no changes" |
| `uv run --locked ruff check .` | Pass: "All checks passed!" |
| `uv run --locked ruff format --check .` | Pass: 35 files already formatted |
| `uv run --locked mypy` | Pass: no issues in 30 source files |
| `uv run --locked lint-imports` | Pass: 5 contracts kept, 0 broken |
| `uv run --locked pytest --cov -v` | Pass: 17 passed, 100% coverage of 51 statements |
| `uv run --locked --python 3.13 poe check` (scratch copy) | Pass: 17 passed |
| `uv build --wheel` (scratch copy) | Pass |
| `uv run --locked alembic upgrade head --sql` | Pass, with an empty transaction |
| Contract tests against `mcp==2.4.0` (isolated environment) | **1 failed**, 10 passed. The failure is the test that asserts version 2.3.0. |

**Not verified:**

- `uv run poe up` and the Docker image. Docker is installed, but its engine was not running.
- Linux. All runs were on Windows.
- GitHub CI. The workflow file was never committed.

## 3. MCP SDK and older protocol code

**Installed:** `mcp==2.3.0`, pinned at `pyproject.toml:13`. CLAUDE.md:101 requires 2.4.1 or later. 2.4.1 was published on 2026-12-23 at 00:59 UTC, so the 7-day cool-down allows it from **2026-12-30 00:59 UTC (06:29 IST)**. It was not tested, to respect that rule.

**Uses of v1 or pre-2026 protocol code: none in `src/` or `tests/`.**

| Pattern | Result |
|---|---|
| `FastMCP` | None |
| `initialize` assumptions | None. The tests pin protocol `2026-07-28` (`test_mcp_sdk_contract.py:15`). |
| `Mcp-Session-Id` | None |
| Server-initiated requests | None. `elicitation/create` at `test_mcp_sdk_contract.py:30` sits inside an `input_required` result, which is the 2026-07-28 form. |

The opposite gap exists: CLAUDE.md:100 says 2025-11-25 clients must be handled, while DESIGN.md:35 leaves them to v2. No code handles them.

### SDK behaviour that affects the design

| Behaviour in 2.3.0 | Evidence | Safer choice |
|---|---|---|
| `Client.call_tool` resends a call when the server answers `HEADER_MISMATCH` (-32020) | `mcp/client/client.py:826-837`. In a probe, one gateway call ran the tool **twice**. | `client.session.call_tool` ran it once and raised the error |
| `Client.call_tool` also answers `input_required` and calls again, up to 10 rounds | `mcp/client/client.py:352`, `_input_required.py:23` (read, not run) | `session.call_tool(..., allow_input_required=True)` |
| `Client` returns parsed models without unknown fields | A tool with an `x-hidden` field came back without it | Tap the transport's read stream. A probe recovered the full raw tool this way. |
| `stdio_client` always merges in default variables | `mcp/client/stdio.py:129`. The server saw `PATH`, `APPDATA`, `USERNAME` and 9 others. An unlisted canary token did **not** leak. | Decide what rule 9 allows, then enforce it |
| `InputRequiredResult` sent to a 2025-11-25 client fails | Reproduced: the server raises a validation error. CLAUDE.md:110 is correct. | Choose the path by `ctx.protocol_version` |

## 4. The 13 security rules

**0 met, 0 broken, 13 not built.** No rule is marked broken because no call can reach an upstream server, so there is nothing to get past yet. The last column gives the call or event that *would* get past the rule if the gateway followed today's code, DESIGN.md or SDK defaults.

| # | Rule | Status | Evidence | What would get past it |
|---|---|---|---|---|
| 1 | Deny on error | Not built | `create_app` never loads `Settings`: the app started with `BASTION_LOG_LEVEL=bogus` and an invalid database URL | Any call made while the config is invalid, if startup stays this way |
| 2 | Fixed check order | Not built | DESIGN.md:44-49 has no data-flow step | A call that sends private data out after untrusted content was read |
| 3 | deny > ask > allow; default ask | Not built | `Decision` (`domain/policy.py:6`) has no precedence. DESIGN.md:110 quarantines unlisted tools instead. | A tool matching both deny and ask, if rules are merged with `max()`: `max(DENY, REQUIRE_APPROVAL)` returns `require_approval`, because the values compare as text |
| 4 | Data flow only makes decisions stricter | Not built | No data-flow code or design | None identified |
| 5 | Check every `tools/call` | Not built | `AuthorizeToolCall` is empty (`application/authorize_tool_call.py:4`). DESIGN.md:72 does plan a check on every call. | None identified |
| 6 | Normalize paths first | Not built | DESIGN.md:122 matches raw globs | `read_file {"path": "/workspace/../etc/passwd"}` and `{"path": "/workspace/.ENV"}`. Both were allowed when the example's globs were run through `fnmatchcase`. |
| 7 | One tool, exact arguments, one use, expiry, recheck policy | Not built | DESIGN.md:74 covers all but the policy recheck | A call approved just before policy changes to deny, then retried |
| 8 | The agent cannot approve its own call | Not built | No approve command exists today. DESIGN.md:75, DESIGN.md:164 and ROADMAP.md:42 plan one. | An agent with a shell running `bastion approve` |
| 9 | Only listed environment variables | Not built | `infrastructure/upstream/__init__.py` is a docstring | Any server started with `stdio_client`, which also receives 12 unlisted variables |
| 10 | Never log raw arguments, results or secrets | Not built | No audit log. DESIGN.md:135 stores raw `evidence` for each finding, including findings on call results. | A result containing a secret that triggers a finding |
| 11 | Logs go to stderr only | Not built | No stdio entry point or logging setup. uvicorn's access log goes to **stdout**, query string included. | Any request, if uvicorn's default logging is kept |
| 12 | Descriptions and results are untrusted | Not built | `InspectToolResult` and the detectors are empty | None identified |
| 13 | Never retry automatically | Not built | No upstream client | Any call through `Client.call_tool` to a server that performs the action, then returns -32020 |

The HARD RULE (decide on raw JSON) is also not built. Its reasoning is sound: contract tests (a) pass and show the SDK dropping fields.

## 5. Phase detail

Every phase from Proxy to Data flow is "not started", because its check has no code and no test behind it.

| Phase | Check | What exists |
|---|---|---|
| Proxy | Same results with and without the gateway | An empty `UpstreamClient` port |
| Policy and audit log | Allow, deny and bypass tests per rule | The `Decision` enum |
| Pinning and inspection | A tool changed after approval is blocked | The `PinStatus` enum |
| Approval | Changed, reused, expired and declined approvals are refused | An empty `Signer` port |
| Data flow | Private plus untrusted data forces a prompt | Nothing |

### Hardening, benchmark and release

- **Tooling:** CI workflow, Dependabot, pre-commit hooks, a `uv.lock` with a 7-day cool-down, and actions and images pinned by hash. The CI workflow has never run.
- **Container:** a Dockerfile with a non-root user, and a compose stack. Neither was verified.
- **Release:** the wheel builds. There is no tag, changelog or published package.
- **Benchmark:** none. There is no `bench/` folder or `poe bench` task.
- **Hardening:** none. There are no limits, timeouts, fuzz tests or property tests. hypothesis is installed but unused.

## Conflicts between the documents

| Topic | CLAUDE.md "Project rules" | Elsewhere |
|---|---|---|
| Transport | Local, stdio (lines 53-54) | HTTP. stdio servers are a non-goal (DESIGN.md:27, 34) |
| Tenancy | Multi-tenant accounts out of scope (58) | Per-tenant policy (DESIGN.md:3) |
| Storage | SQLite (76) | Postgres and Redis (DESIGN.md:28) |
| Unlisted tools | Ask (85) | Quarantine and hide (DESIGN.md:65) |
| Approve command | None (91) | `bastion approve` (DESIGN.md:164, ROADMAP.md:42) |
| Client cannot be asked | Deny (109) | Deny, then approve out of band (DESIGN.md:75) |
| 2025-11-25 clients | Must be handled (100) | Left to v2 (DESIGN.md:35) |
| SDK version | 2.4.1 or later (101) | Exactly 2.3.0 (`pyproject.toml:13`, ADR 0001) |
| Layers | infrastructure → application → domain, with `cli.py` (76-78) | A fourth layer, `interfaces` (CLAUDE.md:13, `pyproject.toml:123`) |
| Progress tracking | `docs/STATUS.md` (114) | Only `docs/ROADMAP.md` (CLAUDE.md:3) |

## 6. Module verdicts

The delete verdicts assume the stdio design wins (question 1). If the HTTP design stays, keep those modules.

| Module | Verdict | Reason |
|---|---|---|
| `domain/findings.py` | Keep | Right place for rule IDs and findings; needs content |
| `domain/policy.py` | Fix | Needs explicit precedence, so deny beats ask |
| `domain/tools.py` | Keep | The raw-JSON fingerprint design is sound |
| `domain/ports.py` | Fix | Needs methods, plus audit-log and approval-store ports |
| `application/authorize_tool_call.py` | Fix | Becomes the ordered pipeline of rule 2 |
| `application/inspect_tool_list.py` | Keep | Matches the pinning phase |
| `application/inspect_tool_result.py` | Keep | Matches the inspection phase |
| `application/approve_tool.py` | Fix | Its admin approval step must fit rule 8 (question 2) |
| `infrastructure/upstream/` | Fix | Must start stdio servers, filter variables and never resend |
| `infrastructure/detectors/` | Keep | Needed for inspection |
| `infrastructure/signing.py` | Keep | Needed for `request_state` on the 2026-07-28 path |
| `infrastructure/telemetry.py` | Delete | Empty, and tracing is not in the new scope |
| `infrastructure/cache/` | Delete | Empty, and Redis is not in the new design |
| `infrastructure/db/__init__.py` | Fix | Change from Postgres to SQLite |
| `infrastructure/db/migrations/`, `alembic.ini` | Delete | Postgres only, with no migrations to lose |
| `config.py` | Fix | Requires Postgres and Redis URLs; should load YAML and deny on error |
| `interfaces/http/` | Delete | A hosted HTTP service is out of scope |
| `interfaces/cli/` | Fix | Move to `cli.py` and add the command that runs the gateway |
| `deploy/`, `.dockerignore` | Delete | They serve only the HTTP stack |
| `tests/contract/` | Keep | The most useful tests here; extend them to cover resends and variables |
| `tests/unit/test_cli.py`, `tests/unit/test_package.py` | Keep | Still valid |
| `tests/unit/test_config.py` | Fix | Follows `config.py` |
| `tests/unit/test_http_app.py` | Delete | Only if `interfaces/http/` goes |
| `pyproject.toml` | Fix | SDK version, unused dependencies, a direct YAML dependency, layer contracts |
| `.github/workflows/ci.yml` | Fix | Add Windows; drop the Docker jobs if `deploy/` goes |
| DESIGN.md, ROADMAP.md, ADR 0001, README.md | Fix | Align with the chosen design |

## Next phase: Proxy

Every other phase needs a call path to attach to. Before writing the spec, commit the scaffold and settle question 1.

The spec in `docs/specs/` should cover the with/without comparison test, one upstream call per client call, raw JSON capture, environment filtering, and logs on stderr only.

## Questions only the owner can answer

1. **Does the new "Project rules" section replace DESIGN.md?** This audit recommends yes: a local stdio gateway with SQLite. DESIGN.md, ROADMAP.md and ADR 0001 would then be rewritten first.
2. **How does a person approve a new or changed tool definition?** Rule 8 bans an approve command, but pinning needs an approval step. One option is to ask through the client, as for calls.
3. **Does rule 9 allow the SDK's default variables?** Many servers will not start without `PATH`. One option is a short, documented base list plus whatever the config lists.
4. **Can `mcp` move to 2.4.1 once the cool-down ends?** It means changing the version test and ADR 0001.
5. **Which MCP client will you use for the Proxy check?** It decides which protocol version and approval path matter first.
