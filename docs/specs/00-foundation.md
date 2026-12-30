# Spec 00: Foundation

**Status:** approved on 2026-12-29 with the changes recorded below.

**Goal:** settle the design as a local stdio gateway, rename the project to `mcp-checkpost`, and remove what the old HTTP design needed. This phase does not build the proxy: no tool call is forwarded at the end of it.

## Decisions

All eight were approved. D1, D3, D4 and D8 were approved with the changes shown here. D2, D5, D6 and D7 were approved on condition that they do not weaken a security rule, add a dependency or widen the v1 scope. They were checked against that condition and pass.

| # | Decision |
|---|---|
| D1 | **Two audit writes with the same call ID:** the decision before forwarding, the outcome afterwards. If the decision write fails, the call is denied. If the outcome write fails, the tool has already run, so the call is never reported as denied: return the real result, log the failure to stderr, and deny all further calls until audit writes work again. A decision with no outcome row means "outcome unknown". |
| D2 | **Pins live in `checkpost.pins.json`**, next to the config file. A person can review it and it hashes as one file. SQLite holds only the audit log and used approvals. |
| D3 | **A new or changed tool is hidden, and calls to it are denied**, until a person pins it and restarts the gateway. The error says exactly that. Hidden tools are logged to stderr at startup. Rule 3's "ask" default applies to pinned tools that no policy rule mentions. |
| D4 | **`--config` is required and must be an absolute path.** The path and the file's hash are logged at startup. The Claude Code setup guide must register the gateway at user scope, so a repo's own `.mcp.json` cannot choose the config. |
| D5 | **`checkpost.yaml` lists a server's variables by name only.** The values come from the gateway's environment, which keeps secrets out of the file. |
| D6 | **`mcp-checkpost check-config --config PATH`** validates a config and refuses a bad one. The Proxy phase's `run` command will use the same loader. |
| D7 | **The decisions are called `ALLOW`, `ASK` and `DENY`.** |
| D8 | **`.env.example` and the `Cache` port are deleted.** The README and the example config must name every environment variable a user must set. |

The gateway itself does not exist yet, so the runtime parts of D1, D3 and D4 are recorded in CLAUDE.md, DESIGN.md and STATUS.md for the phases that build them.

## Delete

| Path | Reason |
|---|---|
| `src/mcp_bastion/interfaces/http/__init__.py`, `app.py` | HTTP service is out of scope |
| `src/mcp_bastion/infrastructure/cache/__init__.py` | Redis |
| `src/mcp_bastion/infrastructure/telemetry.py` | Tracing is out of scope |
| `src/mcp_bastion/infrastructure/db/migrations/env.py`, `script.py.mako`, `versions/.gitkeep` | Postgres migrations, none written |
| `alembic.ini` | Same |
| `deploy/Dockerfile`, `deploy/docker-compose.yml`, `.dockerignore` | HTTP stack |
| `tests/unit/test_http_app.py` | Tests the deleted app |
| `.env.example` | See D8. The gateway needs no variables of its own; a user sets only the ones their config names. |

## Move or rename

| From | To |
|---|---|
| `src/mcp_bastion/` | `src/mcp_checkpost/` (everything not deleted above) |
| `src/mcp_bastion/config.py` | `src/mcp_checkpost/infrastructure/config.py`, rewritten |
| `src/mcp_bastion/application/approve_tool.py` | `src/mcp_checkpost/application/pin_tool.py`; `ApproveTool` becomes `PinTool` |
| `docs/DESIGN.md` | `docs/archive/http-gateway-design.md`, marked as a possible v2 |
| `docs/ROADMAP.md` | Replaced by `docs/STATUS.md` |

`interfaces/cli/main.py` keeps its place. The folder on disk stays `C:\dev\mcp-bastion`.

## Create

| Path | Content |
|---|---|
| `docs/DESIGN.md` | Call flow, check order, data stored, limits |
| `docs/STATUS.md` | The audit's phases, with what is done, what is not, and known limits |
| `docs/THREAT_MODEL.md` | See [Documents](#documents) |
| `checkpost.example.yaml` | A commented example that a test loads, so it cannot go stale |
| `docs/adr/0002-local-stdio-gateway.md` | The change, the reasons, and what we give up |
| `src/mcp_checkpost/infrastructure/upstream/environment.py` | Our base variable list for Windows and for Linux |
| `tests/unit/test_policy.py` | Decision precedence |
| `tests/contract/test_upstream_behaviour.py` | Child process variables and the double-run check |
| `tests/contract/stdio_server.py` | A small raw-JSON server that those tests start |

## Change

| Path | Change |
|---|---|
| `CLAUDE.md` | See [Documents](#documents) |
| `README.md` | New name and purpose; no Docker or `/healthz` steps; states that no tool call is protected yet |
| `docs/adr/0001-mcp-sdk-choice.md` | Marked "amended by ADR 0002". The header guard and the `httpx` question no longer apply. |
| `pyproject.toml`, `uv.lock` | See [Dependencies and tooling](#dependencies-and-tooling) |
| `.github/workflows/ci.yml` | Windows and Linux, each on Python 3.12 and 3.13; both Docker jobs removed |
| `.github/dependabot.yml` | Both Docker sections removed |
| `domain/policy.py` | Explicit precedence; no mention of tenants |
| `domain/ports.py` | `Cache` removed |
| `infrastructure/db/__init__.py` | Docstring: SQLite through the standard library |
| `infrastructure/upstream/__init__.py` | Docstring: stdio servers |
| `src/mcp_checkpost/__init__.py`, `interfaces/__init__.py`, `interfaces/cli/main.py` | New name; `check-config` command |
| `tests/unit/test_cli.py`, `tests/unit/test_package.py` | New name; tests for `check-config` |
| `tests/unit/test_config.py` | Rewritten for YAML |
| `tests/contract/test_mcp_sdk_contract.py` | Only the version assertion and docstring, in the SDK step |

**Left alone:** `docs/AUDIT.md`, as a dated record, and the empty classes that later phases fill in. `PinStatus` still says "quarantined"; the pinning phase will redefine it.

## Code behaviour

### Decision precedence

`Decision` becomes a plain `Enum`, so `<` and `max()` raise an error instead of comparing text. One function, `strictest(first, *rest)`, combines decisions by an explicit rank: deny, then ask, then allow. It needs at least one argument, so an empty set of rules cannot turn into "allow".

### Config

```yaml
version: 1
servers:
  github:
    command: npx
    args: ["-y", "example-server"]
    env: [GITHUB_TOKEN]
```

- Unknown keys, wrong types, a missing file, an empty file and a file with no servers are all refused.
- The path must be absolute. The loader returns the path and a SHA-256 of the exact bytes it parsed.
- **Duplicate keys are refused at every level**, by a loader based on `SafeLoader`. PyYAML silently keeps the last one. In a test, `delete_repo: deny` followed by `delete_repo: allow` loaded as `allow`.
- Server names use lowercase letters, digits and hyphens. This leaves `__` free to separate server and tool names.
- Errors go to stderr with exit code 2. They give the location and reason, never the value, because the file may contain a secret by mistake.
- Policy keys are refused until the policy phase adds them, so nobody can write a rule that is silently ignored.

### Child process variables

The base list starts as what SDK 2.3.0 passes today:

- **Windows (12):** `APPDATA`, `HOMEDRIVE`, `HOMEPATH`, `LOCALAPPDATA`, `PATH`, `PATHEXT`, `PROCESSOR_ARCHITECTURE`, `SYSTEMDRIVE`, `SYSTEMROOT`, `TEMP`, `USERNAME`, `USERPROFILE`
- **Linux (6):** `HOME`, `LOGNAME`, `PATH`, `SHELL`, `TERM`, `USER`

The SDK merges its defaults in whatever we pass, so our list cannot *remove* one. The test makes a change visible, and we then accept the new variable or stop using the SDK's launcher.

## Tests

Written first and shown failing, then made to pass.

| Test | Proves |
|---|---|
| All 9 ordered pairs of decisions | Deny beats ask, and ask beats allow, in both orders |
| Comparing two decisions with `<` raises an error | The text comparison cannot return |
| A valid config loads; each refusal case above fails | Strict loading |
| A duplicate key at the top level, inside a server, and inside a nested rule | Duplicates are refused at every level |
| A relative path is refused; the path and hash are logged to stderr | D4 |
| `checkpost.example.yaml` loads, and the README names its variables | D8 |
| A refused config containing a fake secret | The secret is not in the output |
| `check-config` returns 0 or 2, with errors only on stderr | Refusal is visible from the command line |
| A real child process reports its variables | It has only our list plus the listed names, and an unlisted fake token is absent |
| A server answers the first call with -32020 | `Client.call_tool` runs the tool twice; `client.session.call_tool` runs it once |

The variable test also gives a dummy value to any SDK default the machine lacks. Otherwise a new default could go unnoticed on a machine where it is unset.

**The 17 existing tests:** 13 stay. Of those, two change for the new name and one changes its version number in the SDK step. The three config tests are replaced because they test Postgres and Redis settings. The one HTTP test is deleted with the app.

## Dependencies and tooling

| | Packages |
|---|---|
| Stay | mcp, pydantic, typer; all dev tools not listed below, including hypothesis and httpx2 (used by the contract tests) |
| Add | pyyaml; types-pyyaml (dev, for mypy) |
| Remove | alembic, asyncpg, fastapi, httpx, opentelemetry-exporter-otlp, opentelemetry-sdk, pydantic-settings, redis, sqlalchemy, structlog, uvicorn; respx (dev) |

- `starlette`, `uvicorn` and `opentelemetry-api` will still appear in `uv.lock`, because `mcp` itself needs them.
- **SQLite:** the standard library's `sqlite3`. Two small tables do not justify SQLAlchemy. This phase creates no tables.
- **Type hints:** mypy `strict` for the whole repo. Today's code already passes it.
- **Import rules:** `domain` and `application` may not import `socket`, `sqlite3`, `subprocess`, `mcp` or `mcp_types`. import-linter catches these.
- **Private SDK modules:** import-linter cannot ban `mcp.shared`, because it rejects submodules of outside packages. A ruff rule (`TID251`) will ban `mcp.shared` and the `mcp_types._v*` modules instead.

## Documents

**CLAUDE.md** becomes one consistent file:

- **Removed:** the stateless HTTP description, the Docker commands, the `config.py` rule, and the lines naming DESIGN.md as the source of truth over the rules and ROADMAP.md as the tracker.
- **Kept:** the HARD RULE, the dependency rules, the git rule, and the `interfaces` layer.
- **Rules 1 and 2:** reworded as in D1.
- **Rules 3 and 5:** say what happens to an unpinned or changed tool, as in D3.
- **Rule 14, new:** the `--config` rules in D4.
- **Rule 8:** "The agent must have no way to approve its own call. No command, tool or file approves a call. Tool definitions are different: a person approves them with the pin command, which runs only in an interactive terminal. The gateway reads policy and pins only at startup and logs their hashes."
- **Rule 9:** "Each server gets only the base variables listed in our own code, plus the variables named for it in `checkpost.yaml`. A test starts a real child process and fails if it sees any other variable."
- **Rule 13, added:** "Call upstream tools only through `client.session.call_tool`, never `Client.call_tool`, which can run a tool twice."

**THREAT_MODEL.md** will state these limits plainly:

- An agent's built-in shell and file tools do not go through the gateway. Neither do MCP servers configured directly in the client.
- An agent with a shell under your user account can edit the policy, pins and audit database, start a server directly, or imitate an interactive terminal to run the pin command.
- Upstream servers run with your user's permissions. The gateway does not sandbox them.
- Pinning detects change. It does not prove that the first version was safe.
- Inspection can miss an attack, and a person can approve a bad call.

**ADR 0002** gives these reasons, inferred from the project's scope and approved with this spec: one developer protecting one local agent, clients that already start servers over stdio, and no database or container to run. What we give up: remote and HTTP servers, multiple tenants, scaling out, central audit and administration, tracing, and approval outside the client.

## Order of work

1. Documents, moves and deletions, then the rename and dependency changes.
2. Failing tests, then the code for precedence, config and variables.
3. Tooling and CI, then the exit check. **You commit.**
4. **SDK step, only when the owner says the cool-down is over:** move `mcp` to 2.4.1, then run the variable test. It should fail if the default list grew. The new names are shown to the owner before any is added. Then the exit check again, and a second commit.

## Exit check

```
uv lock --check
uv run --locked poe check
```

The second command runs ruff, the format check, mypy, import-linter and pytest. The import rules are proved separately: one bad import for each contract and each ruff ban, added to a temporary copy, with the failure shown.

Then a search for `bastion`, Redis, Postgres and FastAPI. Expected results outside `docs/archive` and the ADRs:

- `docs/AUDIT.md` and this spec, because they record the change.

The GitHub repo is being renamed to `mcp-checkpost`, so links and the CI badge use the new name.

**Not provable on this machine:** the Linux run. On Linux, a Python child process can add `LC_CTYPE` to its own variables. The test will turn that off, but only CI can confirm it.
