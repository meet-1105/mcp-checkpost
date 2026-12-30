# Status

The only progress tracker for this project. "Done" needs a passing test or command output.

| Phase | Status |
|---|---|
| 0. Foundation | Partly done: only the first CI run is open |
| 1. Proxy | Not started |
| 2. Policy and audit log | Not started, except how decisions combine |
| 3. Pinning and inspection | Not started |
| 4. Approval | Not started |
| 5. Data flow | Not started |
| 6. Hardening, benchmark, release | Not started |

**No tool call is protected yet, because there is no gateway to send one through.**

## 0. Foundation

Spec: [00-foundation.md](specs/00-foundation.md)

Done:

- The design is settled as a local stdio gateway ([ADR 0002](adr/0002-local-stdio-gateway.md)), with a [threat model](THREAT_MODEL.md).
- The project is renamed, and the HTTP, Postgres and Redis parts are removed.
- Decisions combine as deny, then ask, then allow. Every pair is tested in both orders.
- The config loader refuses invalid files, unknown keys and duplicate keys at every level. It never runs code from the file or repeats a value. `check-config` reports the result.
- A test starts a real child process and compares its variables with our list.
- A test shows that `Client.call_tool` can run a tool twice and `client.session.call_tool` runs it once.
- Rule 1 says what the agent is told when a call fails: denied before sending starts; completed, withheld or unknown after it. The behaviour itself is built in later phases.
- `mcp` is at 2.4.1, and the contract tests pass on it. The base variable list gained six Windows system paths ([ADR 0001](adr/0001-mcp-sdk-choice.md)).
- Strict type checking in every layer, and import rules for I/O and MCP modules.

Not done:

- A first CI run on Windows and Linux. Everything so far ran on Windows only.

## Exit checks for the next phases

| Phase | Done when |
|---|---|
| Proxy | The same calls give the same results with and without the gateway, on 2026-07-28 and 2025-11-25. A timeout, a cancellation, a server crash and a broken connection each return unknown as a tool error, and the server sees the call only once. |
| Policy and audit log | Each rule has allow, deny and bypass tests. Failed decision and outcome writes behave as rule 1 says, and the next start logs forwarded calls with no outcome as unknown. |
| Pinning and inspection | A tool changed after pinning is blocked, and the error names the pin command and the restart. A blocked result and a failed inspection both return withheld as a tool error. |
| Approval | Changed, reused, expired and declined approvals are refused |
| Data flow | Private plus untrusted data forces a prompt before an external call |
| Hardening, benchmark, release | To be set in its spec |

The audit log spec must also settle how several gateways share one log. Claude Code may start one per session, and a new one must not mark another's running calls as unknown.

**The Proxy phase must not start a program from the current folder.** The SDK looks commands up with `shutil.which`, which on Windows checks the current folder first. In a test, a planted `npx.cmd` was run instead of the real one. Resolve each command to an absolute path from `PATH` only, and refuse to start if it isn't found. The test must plant a fake command and clear `NoDefaultCurrentDirectoryInExePath`. Claude Code's shell sets that variable, which hides the problem.

The Proxy phase also needs a `run` command that logs the config's path and hash, a test that no code calls `Client.call_tool`, `encoding_error_handler="strict"` for every server with a test for invalid bytes, and a Claude Code setup guide that registers the gateway at user scope.

## Known limits

- Our base variable list matches SDK 2.4.1. The Linux list comes from reading the SDK, not from a run.
- The config accepts servers only. Policy keys are refused until the policy phase adds them.
