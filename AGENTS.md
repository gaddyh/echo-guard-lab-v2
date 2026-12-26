# Lab instructions

## Echo Guard cross-repository directory

These repositories belong to the same product ecosystem but have distinct
owners of behavior. The GitHub repositories below are the canonical locations;
the checkout names are suggestions for sibling directories in a shared
development workspace, not guaranteed local paths.

| Repository / checkout name | Canonical GitHub location | Owns / read first |
|---|---|---|
| `echo-v2` | https://github.com/gaddyh/echo-v2 | Production application: ingestion, identity registry and persistence, analyzer orchestration, alert policy, product UI, Ops Center and deployment configuration. Read `AGENTS.md`, `docs/architecture/whatsapp-ingestion.md` and `docs/architecture/guard.md` as relevant. |
| `guardmyteen_ai` | https://github.com/gaddyh/guardmyteen_ai | Standalone AI runtime: cognitive and newsletter analysis, pseudonymization model contracts, prompts, Gold cases and EDD. Read `AGENTS.md` and `docs/behavioral-contract.md`; Echo owns production orchestration and dependency pins. |
| `upcloud-waha-lab` | https://github.com/gaddyh/upcloud-waha-lab | WAHA/GOWS transport, UpCloud worker provisioning, batch agent, session management, ACK/retry/parked-message recovery and transport experiments. Read `AGENTS.md` and `exp/ECHO_API.md`. Access requires repository authorization. |
| `echo-whatsapp-connector` | https://github.com/gaddyh/echo-whatsapp-connector | Baileys transport, linked-device auth, connection lifecycle and provider event normalization. Read `AGENTS.md` and `README.md`. |
| `echo-guard-lab-v2` | https://github.com/gaddyh/echo-guard-lab-v2 | Independent synthetic EDD scenario generation, reviewed labels, distribution and provenance; not production orchestration. Read `AGENTS.md` and `README.md`. |

### Mandatory systemic-gap review (EDD)

Whenever a bug, missing capability, or new mechanism is discovered,
investigate whether it represents a broader systemic gap **before
implementing a fix, and again during code review**.

- Trace the underlying behavior end to end across relevant chat types,
  providers, event types, processing paths, analyzers, and related
  repositories. Check actual code, contracts, and tests; do not assume
  unaffected paths are safe merely because the original incident did not
  involve them.
- Identify existing shared mechanisms and prefer a common architectural
  solution over an incident-specific patch when the semantics are shared.
  Preserve intentional differences, repository ownership, and product
  policy; do not generalize blindly or expand scope without evidence.
- Check downstream consequences for privacy, identity, persistence,
  ordering, idempotency, concurrency, retries, analysis scheduling, and
  deployment compatibility wherever relevant.
- Document which paths are affected, unaffected (with evidence), or still
  unverified, and why any narrower scope is intentional. Add regression
  tests and, for AI behavior changes, EDD evaluations covering the
  relevant variants. Flag remaining cross-repository work explicitly.

### Working across repositories

- First look for sibling checkouts (for example, `../echo-v2`); verify the
  checkout's Git remote and current revision. If absent, use the canonical
  GitHub URL for authorized read access or cloning. Do not assume a fixed
  machine-specific path, credentials, branch, or deployed revision.
- Read the target repository's own `AGENTS.md` and relevant contracts before
  investigating or editing it. Its local instructions govern work there.
- Trace cross-service failures end to end: transport/wire behavior in the
  appropriate connector, ingestion and identity/persistence in Echo, and
  AI behavior in GuardMyTeen AI. Do not patch the wrong layer to mask an error.
- Verify both sides of any shared contract against actual code and tests.
  Coordinate separate PRs with explicit dependencies, compatibility,
  integration tests, rollout order and rollback instructions where needed.
- Verify the actual pinned revision and deployed version before drawing
  production conclusions. A change in a dependency repository does not
  automatically update Echo. Do not change pins, deploy, replay parked rows
  or alter production data without the required authorization.
- Never copy credentials, session keys, raw child messages or other sensitive
  data between repositories. Use synthetic fixtures and redacted evidence.
- Keep this directory synchronized across these repositories when their
  canonical locations or responsibilities change.

Keep the lab independent of production. Prefer simple, dependency-free code. Preserve exact source provenance; never silently edit message text or legacy labels. New category/role annotations require human review before gold promotion. Keep ambiguous cases outside active signal/noise sets. Preserve source-family split boundaries and avoid train/test leakage. Never commit real child messages, secrets, or personal data. Keep PPI sampling separate from synthetic EDD generation. Run tests before committing.
