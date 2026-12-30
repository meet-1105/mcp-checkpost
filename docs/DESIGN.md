# Design

mcp-checkpost is a local gateway between one AI agent and several MCP servers. The agent's client starts it over stdio, and it starts the real servers as child processes. It allows, denies or asks a person about each tool call.

**This describes the target.** [STATUS.md](STATUS.md) says what is built. The security rules are in [CLAUDE.md](../CLAUDE.md), and the limits are in [THREAT_MODEL.md](THREAT_MODEL.md).

```
 Claude Code / Cursor
        │ stdio
        ▼
  mcp-checkpost ──── checkpost.yaml        servers and policy, read at startup
        │       ──── checkpost.pins.json   pinned tool definitions, read at startup
        │       ──── SQLite                audit log, used approvals
        │ stdio, one child process each
        ▼
  MCP servers
```

## Startup

1. Load the config from `--config`, which must be an absolute path. Refuse to start on any problem.
2. Load the pins. Log the path and SHA-256 of both files to stderr.
3. Start each server with only the base variables and the ones the config names.
4. Read each server's tool list as raw JSON and fingerprint every tool.
5. Hide each tool that is unpinned or has changed, and log it to stderr.
6. Log every decision that was forwarded but has no outcome row as **unknown**. The last run ended before it could.

Changes to the policy or pins take effect only after a restart.

## One tool call

Steps 1 to 5 happen before the call is sent. Any failure there means the call is **denied** and the tool did not run.

| Step | What happens | If it fails |
|---|---|---|
| 1. Validate | The request is well formed, and the tool is pinned and unchanged | Deny. For an unpinned or changed tool, the error says that a person must run the pin command and restart the gateway. |
| 2. Policy | Match the rules after normalizing paths. The default is ask. | Deny |
| 3. Data flow | If private and untrusted data have both been read, an external call needs a prompt. This can only make the decision stricter. | Deny |
| 4. Approval | If the decision is ask, ask the person through the client. When the approved call comes back, check policy again. | Deny, also when the client cannot ask |
| 5. Log the decision | Write a row with a new call ID | Deny |
| 6. Forward | Send the call once, with `client.session.call_tool` | Outcome: unknown |
| 7. Inspect | Scan the raw result | Outcome: withheld |
| 8. Log the outcome | Write a second row with the same call ID | Return the real outcome, log the failure to stderr, and deny all further calls until audit writes work again |

Denied calls get a decision row too.

### Once sending has started

From the moment the gateway starts sending the call, it never says "denied" and never retries. It reports one of three outcomes:

| Outcome | When | What the agent gets |
|---|---|---|
| completed | The server replied, including with its own error | The server's reply |
| withheld | The server replied, but inspection failed or blocked the result | A tool error: the call was completed and the result was withheld |
| unknown | A timeout, a cancellation, a server crash or a broken connection | A tool error: the tool may have run, so check before trying again |

If the gateway itself crashes, it cannot reply. The next start logs the call as unknown.

A failure after the decision row but before sending is still a denial. The gateway records that the call was not sent, so the next start does not log it as unknown. If it crashes in that gap, it cannot tell whether sending had started, so the call is logged as unknown.

**Why the audit log is written twice.** Once a tool has run, a failed write cannot undo it. Reporting that call as denied could make the agent try again and repeat the action. The first row is written before anything is sent, so a crash cannot hide a call.

Decisions combine by explicit rank: deny, then ask, then allow.

## Raw JSON

The SDK's client returns parsed models that drop fields it does not know, so text hidden in one would escape a scan. Fingerprints and scans therefore use the JSON from the transport, before the SDK parses it.

## Approval

The client's protocol version decides the path:

- **2026-07-28:** return `InputRequiredResult` with a signed `request_state`. The client answers and sends the call again.
- **2025-11-25:** call `elicit_form` on the session.

An approval covers one tool and one exact set of arguments, works once, and expires. No command, tool or file can approve a call.

Pinning is separate. A person runs the pin command in an interactive terminal, sees the definition or what changed, and accepts it.

## Data stored

| Where | What | Never |
|---|---|---|
| `checkpost.yaml` | Servers, variable names, policy | Secret values |
| `checkpost.pins.json` | Each pinned definition as raw JSON, with its fingerprint | |
| SQLite, audit log | Call ID, time, server, tool, arguments hash, decision, rule IDs, outcome | Raw arguments, results or secrets |
| SQLite, approvals | IDs of used approvals and when they expire | |

SQLite uses the standard library's `sqlite3`. The data-flow state lives in memory and lasts as long as the gateway process.

## Setup

The Claude Code guide, written in the Proxy phase, must register the gateway at **user scope**. At project scope, a repo's own `.mcp.json` could start the gateway with a different config.

## Limits of v1

- Local stdio servers only. No remote or HTTP servers.
- One person and one agent per gateway process.
- It sees only calls made through it. See the [threat model](THREAT_MODEL.md).
- Tools only. Whether to pass on MCP resources and prompts is for the Proxy spec to settle.
