# Roadmap

The single tracker for this project. Milestones come from [DESIGN.md §10](DESIGN.md#10-milestones). Tick an item when it is done and verified.

## M0: Repo, tooling, CI, compose skeleton

Done when CI is green on an empty package.

- [x] uv project, src layout, locked dependencies with the 7-day `exclude-newer` rule
- [x] Clean Architecture skeleton with import-linter contracts
- [x] `create_app` with `GET /healthz`, and `bastion version`
- [x] Settings from the environment, with `.env.example`
- [x] ruff, mypy, pytest, coverage, poe tasks, pre-commit
- [x] Async Alembic environment (no migrations yet)
- [x] Dockerfile and compose file, images pinned by tag and digest
- [x] CI workflow and Dependabot config written
- [x] SDK contract tests, ADR 0001 accepted
- [x] README, CLAUDE.md, DESIGN.md updates
- [ ] Compose stack starts and `/healthz` answers (`compose-smoke` CI job)
- [ ] CI green on GitHub

## M1: Transparent proxy, transport guard, OTel, audit log

Done when a real client works through the gateway and traces show in Jaeger.

- [ ] Settle the ADR 0001 open question: `httpx` or `httpx2`, and `respx` support
- [ ] Transparent proxy for `POST /mcp/{server}`
- [ ] Transport guard: headers ↔ body, size, protocol version
- [ ] OpenTelemetry spans, `traceparent` propagated in `_meta`
- [ ] Audit log, with the first migration
- [ ] nginx in front of 2 gateway replicas in compose
- [ ] A real client works through the gateway; traces show in Jaeger

## M2: Fingerprinting, pinning, quarantine, rug-pull handling

Done when the rug-pull demo works end to end.

- [ ] Fingerprint the full raw tool object (RFC 8785)
- [ ] Tool pins and version history
- [ ] Quarantine for unknown tools
- [ ] Rug-pull handling: serve pinned, and strict mode
- [ ] `bastion approve` and `bastion diff`
- [ ] Rug-pull demo works end to end

## M3: T0 and T1 detectors

Done when the rules are unit-tested and have IDs.

- [ ] T0: hidden Unicode, instruction markers, sensitive targets, encoded payloads
- [ ] T1: cross-server references, name collision and squatting, anomaly
- [ ] Global tool index
- [ ] Detectors walk every string in the raw object recursively
- [ ] Every rule is unit-tested and has an ID

## M4: Policy engine and MRTR approval

Done when the approval demo works with Claude as the client.

- [ ] Policy engine, YAML loaded into Postgres and versioned
- [ ] MRTR approval with signed `requestState`
- [ ] Out-of-band approval fallback
- [ ] Check whether Claude and Cursor send MRTR input responses (DESIGN.md §11 Q2)
- [ ] Approval demo with Claude as the client

## M5: Result inspection, rate limits, redaction

Done when the indirect-injection demo is blocked or annotated.

- [ ] Result inspection: injection, hidden Unicode, secrets and PII, size
- [ ] Actions: pass, redact, annotate, block
- [ ] Rate limits
- [ ] Indirect-injection demo blocked or annotated

## M6: Benchmark and release material

Done when `uv run poe bench` reproduces the published numbers.

- [ ] Attack and benign sets
- [ ] Detection, end-to-end and overhead metrics
- [ ] Demo servers in compose
- [ ] Prior-art comparison in the README (DESIGN.md §11 Q3)
- [ ] README results, architecture diagram, 3-minute demo video
- [ ] `uv run poe bench` reproduces the published numbers
