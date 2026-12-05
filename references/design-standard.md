# Design Standard

Use this as a menu, not a checklist. A design artifact needs the approved requirements revision, an explicit AC disposition table, a compact responsibility/contract design, and testing/validation. Add state, data, external-effect, security, operations, rollout, and ADR blocks only when the change makes them relevant. For `lite`, use `N/A — <reason>` rather than inventing sections.

```markdown
# Design Document: <spec title>

<!-- SPEC-REVISION: DESIGN=<integer> -->
<!-- BASED-ON: REQUIREMENTS=<revision> -->
<!-- SPEC-GATE: DESIGN=PENDING -->

## Design context
- Approved requirements revision:
- Detail level: lite | standard | high
- Repository revision:
- Design goals:
- Constraints:
- Explicit non-goals:

## Requirements disposition summary
| AC ID | Design IDs | Disposition | Evidence level | Notes |
|---|---|---|---|---|

## Architecture and contracts
- Context/responsibility boundaries:
- Trust boundaries and external dependencies (when present):

## DES-<DOMAIN>-001 — <design element>
### Responsibility
### Inputs and outputs
### Preconditions and postconditions
### Interfaces/contracts
### Failure behavior
### Requirement mapping

## Applicable behavior details (when relevant)
- State transitions and forbidden states:
- Data ownership, schema constraints, migration, and retention:
- Transaction, concurrency, retry, timeout, idempotency, and recovery:
- Authentication, authorization, privacy, secrets, and audit:
- External delivery, reconciliation, metrics, logs, and alerts:
- Activation, rollout, and rollback:

## Testing strategy
| Test ID | Level | Scenario | AC IDs | Design IDs | Required evidence |
|---|---|---|---|---|---|

## Alternatives and ADRs (only for material choices)
## ADR-<DOMAIN>-001 — <decision>
- Context:
- Options:
- Decision:
- Rationale:
- Consequences:
- Revisit trigger:

## Design validation
- Review cycles (when a review was performed):
- Requirements coverage:
- Repository assumptions verified:
- P0 open:
- P1 open:
- Gate D result: PASS | FAIL
- Upstream changes made:

<!-- SPEC-GATE: DESIGN=PASS -->
```

## Design rules

- Map every behavior-changing AC exactly once in the disposition table; use `N/A` only with a reason in Notes. An AC mentioned only in prose is not mapped.
- Evidence levels are `unit | mock | contract | integration | sandbox | live | unverified` when external/provider or real-artifact acceptance depends on them.
- Do not change an AC while explaining how to implement it.
- Separate database commit, queue dispatch, provider acknowledgement, and final business confirmation when those stages exist.
- State the real consistency guarantee and use enforced schema constraints for critical uniqueness and relations.
- Include failure, retry, duplicate, concurrent, timeout, and recovery details only when applicable.
- Avoid speculative filenames or symbols that repository evidence does not support.
- Prefer automated evidence gates over manual review queues.
- If activation is in scope, define deterministic evidence and a concrete rollback; do not create a later calendar step.

## Lite profile

For `lite`, keep the disposition matrix, architecture/contract sketch, and testing strategy. Omit state/data/external-effect/operations sections when they do not exist.

