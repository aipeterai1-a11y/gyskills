# Review Taxonomy

## Severity

- **P0 — Critical:** Could cause security breach, money loss, destructive data loss, legal/compliance violation, duplicate irreversible side effect, or fundamentally wrong product behavior. Always blocks.
- **P1 — Major:** Missing or contradictory behavior, infeasible design, broken traceability, unsafe migration, public compatibility break, unhandled common failure for a real risk, or a task plan that cannot be executed reliably. Always blocks.
- **P2 — Moderate:** Important clarity, operability, testability, maintainability, edge-case weakness, or **over-ceremony that slows delivery without reducing real risk**. Repair automatically when possible; may be accepted with explicit rationale.
- **P3 — Minor:** Editorial, naming, formatting, or low-impact improvement. Does not block.

## Finding format

```markdown
### FIND-<PHASE>-NNN — <title>
- Severity: P0 | P1 | P2 | P3
- Artifact and IDs:
- Evidence:
- Problem:
- Impact:
- Root cause: requirements | design | tasks | repository evidence | unresolved decision | over-ceremony
- Proposed repair:
- Resolution:
- Status: open | repaired | accepted | blocked
```

## Review dimensions

### Requirements
- completeness for the chosen detail level;
- internal consistency;
- ambiguity that changes behavior;
- atomicity and observability;
- source/evidence quality;
- scope leakage;
- error and no-side-effect behavior **when side effects exist**;
- authorization/security/privacy **when trust boundaries exist**;
- data/time/money canonicalization **when used**;
- asynchronous and concurrency semantics **when concurrent effects exist**;
- compatibility and operational behavior **when claimed**;
- **over-ceremony**: invented soak windows, delayed enablement, unnecessary dual systems.

### Design
- requirements fidelity;
- repository feasibility;
- component boundaries needed for the work;
- contract completeness for real interfaces;
- state and data integrity when state/data change;
- transaction and concurrency safety when effects are concurrent;
- external-effect guarantees when external calls exist;
- security/privacy when applicable;
- reliability/operations proportional to risk;
- migration/rollout/rollback that can finish without forgotten switches;
- testability and traceability;
- **over-engineering** that adds stages without user request or irreversible need.

## Final Integrity categories

Use these categories when reviewing the combined artifacts:

- `context-conflict` — actors, states, contracts, compatibility, or side effects change meaning across artifacts;
- `duplicate-behavior` — requirements or ACs describe the same behavior without a declared distinction;
- `duplicate-ownership` — design elements or tasks claim the same responsibility or critical scope;
- `mock-evidence-mismatch` — mock/fake/stub evidence is presented as live, provider, or production evidence;
- `unsupported-claim` — a repository, provider, or completion claim has no evidence and is not labeled as an assumption;
- `verifier-overclaim` — a command proves less than the task or AC claims;
- `placeholder-or-invented-fact` — unresolved placeholder, TODO/TBD, or unsupported symbol affects acceptance;
- `stale-final-input` — final audit/state revisions or hashes do not match the reviewed artifacts.

### Tasks
- complete upstream coverage;
- no invented semantics;
- executable granularity (prefer fewer shippable outcomes over micro-ceremony);
- dependency correctness;
- safe parallelization only when real;
- verification completeness for actual risks;
- migration and rollout order when required;
- evidence contract;
- executor-compatible command fences and concrete repeatable verifier commands;
- separation of verifier commands from one-shot/operator mutations;
- planning versus execution lifecycle consistency;
- no premature completion status;
- no “wait N days / flip flag later” tasks unless user-owned process.

## Over-ceremony findings (repair by default)

Classify and auto-repair unless user explicitly requested the ceremony:

| Pattern | Suggested severity | Repair |
|---|---|---|
| Multi-day/week observation before activation | P1 if it is the only enablement path; else P2 | Replace with a same-delivery deterministic evidence gate when activation is in scope |
| Default-off flag + separate later enable task | P2 | Remove the deferred step unless a real kill switch or user-requested rollout needs it |
| Invented canary ladder (5/25/100) without request | P2 | Use immediate activation plus a tested rollback, or document the requested stages |
| Human review queue for every write path | P2 | Keep human authorization only for irreversible external side effects |
| Full concurrent/idempotent matrix for pure CSS/copy | P3/P2 | Mark N/A |
| Mandatory audit/state/hash files for a lite spec | P2 | Run Gate F only when risk, resume/execution, or the user requires it |
| Mandatory Stop conditions section on every task | P3 | Keep the section only where a real halt decision exists |
| Traceability ID repeats flagged as “duplicate definition” | P3 noise | Ignore; only real dual definitions are defects |

## Duplicate / retry / concurrency guidance

- Block (P0/P1) when a duplicate request can double-charge, double-grant, double-delete, or corrupt unique business state.
- Do not block when the operation is read-only, pure presentation, or naturally last-write-wins with no money/security impact — document N/A instead of inventing fingerprint stores.

## Repair ownership

Repair the earliest artifact that is wrong:

- Product behavior, scope, actors, success criteria, or observable failure: requirements.
- Technical realization, state/data/API contract, operational mechanism, or test architecture: design.
- Work ordering, granularity, dependencies, file scope, or verification commands: tasks.
- Invented delay/approval ceremony with no user decision: requirements first (remove policy), then sync design/tasks.

Never patch a downstream document to conceal an upstream contradiction.
Never “fix” incompleteness by adding a 14-day wait.
