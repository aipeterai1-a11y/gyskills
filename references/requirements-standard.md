# Requirements Standard

Use this as a menu, not a checklist. Every spec needs enough metadata to identify the request, a repository-grounded outcome/scope, applicable behavior requirements with stable IDs, and a validation result. Add the optional blocks only when they change acceptance. For `lite`, keep the document short and mark omitted risk areas `N/A — <reason>`.

```markdown
# Requirements Document: <spec title>

<!-- SPEC-REVISION: REQUIREMENTS=<integer> -->
<!-- SPEC-GATE: REQUIREMENTS=PENDING -->

## Metadata
- Spec ID:
- Work type:
- Detail level: lite | standard | high
- Owner:
- Created:
- Repository revision:
- Source request:
- Workflow mode:

## Problem, outcome, and scope
### Problem
### Users and stakeholders
### Desired observable outcome
### In scope
### Out of scope / non-goals

## Evidence and decisions
### Evidence ledger
| Evidence ID | Verified fact | Source | Confidence | Implication |
|---|---|---|---|---|

### Decisions, assumptions, and open questions (when present)
| ID | Statement | Source or validation plan | Status | Affected IDs |
|---|---|---|---|---|

## Functional requirements

## REQ-<DOMAIN>-001 — <behavioral capability>
**User story:** As <actor>, I want <capability>, so that <outcome>.
- Priority: MUST | SHOULD | COULD
- Source:
- Risk: Critical | High | Medium | Low

### AC-<DOMAIN>-001-A — <atomic scenario>
GIVEN <precondition>
WHEN <trigger>
THEN the system SHALL <observable result>
AND <additional result when needed>
- Verification: Feature | Integration | Contract | Unit | Property | Manual | Metric
- Failure behavior:
- Compatibility behavior:

## Applicable constraints (when they change acceptance)

### NFR-<DOMAIN>-001 — <quality target>
- Target:
- Measurement boundary:
- Environment/load assumptions:
- Verification method:
- Failure threshold:

### Cross-cutting contracts
- Authorization and identity:
- Security and privacy:
- Data retention and migration:
- Compatibility and versioning:
- Operations and observability:
- Activation/rollback: describe only when the change has that decision; otherwise `N/A — no activation decision in scope`.

### INV-<DOMAIN>-001 — <domain invariant>
For every <state/input>, <property> SHALL remain true.
- Validated by:

## Traceability and validation
| Requirement/AC | Source | Risk | Verification type | Notes |
|---|---|---|---|---|

- Review cycles (when a review was performed):
- Detail level applied:
- P0 open:
- P1 open:
- P2/P3 accepted (when applicable):
- Gate R result: PASS | FAIL
- Blocking decisions:

<!-- SPEC-GATE: REQUIREMENTS=PASS -->
```

## Acceptance criterion rules

- One criterion describes one scenario or invariant and names its trigger, observable result, side effects, and no-side-effect behavior when relevant.
- Avoid implementation names unless they are contractual constraints.
- Define time targets with start point, end point, environment, and measurement method.
- Define money precision, units, currency, rounding, and canonical representation when money is in scope.
- Define duplicate, concurrent, retry, timeout, cancellation, and partial-failure behavior only when those risks exist.
- Distinguish synchronous acknowledgement from asynchronous final outcome when async exists.
- State compatibility promises explicitly and make them testable.
- Use `unit | mock | contract | integration | sandbox | live | unverified` when evidence level affects acceptance. Pure local behavior does not require live evidence.

## Activation and enablement

- If activation is in scope, use deterministic evidence that can pass in the same delivery; do not invent calendar waits or a forgotten later enablement task.
- Human authorization is for irreversible external actions the user must own, not for every feature toggle.

## Lite profile

For `lite`, collapse evidence/decisions into a short list, omit NFRs and cross-cutting blocks that do not affect acceptance, and keep ACs proportional to real user-visible outcomes.

