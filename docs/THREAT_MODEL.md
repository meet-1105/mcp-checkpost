# Threat model

This covers the v1 design. Most of it is not built yet: see [STATUS.md](STATUS.md). Until the gateway exists, it protects nothing.

## What it is meant to protect

Your files, credentials and accounts, when an AI agent uses them through MCP tools.

## Who is trusted

| Party | Trusted? |
|---|---|
| You, at an interactive terminal | Yes |
| The config and pins, as read at startup | Yes |
| The MCP client (Claude Code, Cursor) | Yes, to show you prompts and return your real answer |
| The agent | No. It may be following instructions hidden in something it read. |
| Tool descriptions and results | No. They are data, never instructions. |
| MCP servers | Only partly. They run on your machine, but may change or send harmful content. |

## What it is designed to stop

- **A tool changing after you approved it.** Calls are denied until a person pins the new definition.
- **Hidden instructions in a tool's description or result.** Inspection covers the raw JSON, including fields the SDK drops.
- **A risky call.** Policy denies it or asks you.
- **Private data leaking out.** Once private and untrusted data have both been read, an external call needs your approval.
- **Reusing or altering an approval.** Each covers one exact call, once, for a limited time.
- **A repo replacing a server's program.** On Windows, a bare command such as `npx` can run an `npx.cmd` from the current folder, with that server's secrets. The gateway must find each command itself and never look in the current folder. The Proxy phase builds this.
- **Secrets reaching the wrong server.** Each server gets a fixed base list of variables plus the ones named for it.
- **A repo supplying its own policy.** The config path is explicit and absolute, and the gateway is registered at user scope.

## What it does not stop

- **The agent's built-in tools.** Its own shell and file tools do not go through this gateway. Neither do MCP servers set up directly in the client. If the agent can run `curl` or read your files itself, policy here does not apply. Use the client's own permission settings for those.
- **An agent with a shell under your user account.** It could edit the policy, pins or audit database, start a server directly, or imitate an interactive terminal to run the pin command. Edits to policy and pins take effect only at the next restart, and the logged hashes let you notice them, but nothing prevents them. Stopping this needs a separate user account or a sandbox.
- **A malicious server's own actions.** Servers run with your permissions and are not sandboxed. The gateway checks calls and results, not what a server does by itself.
- **A tool that was bad from the start.** Pinning detects change. It does not prove that the first version was safe.
- **Every hidden instruction.** Inspection can miss an attack.
- **Your own mistakes.** A person can approve a bad call, more easily after many prompts.

## Smaller limits

- The audit log is an ordinary file. It is not tamper-proof.
- The log stores hashes of arguments. Someone who can read it could guess a short or predictable argument and confirm the guess.
- Every server sees the base variables, which include your username and home folder.
- If the machine crashes mid-call, the log may show "outcome unknown". Check the affected service yourself.
- Tampered dependencies are out of scope, though a 7-day delay on new packages and pinned versions lower the risk.
