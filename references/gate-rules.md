# Gate Rules

Gates are validation results, not default approval pauses. Apply the smallest set that proves the selected spec. Omit inapplicable sections with `N/A — <reason>`; do not invent delay or approval ceremony. `references/review-taxonomy.md` owns finding severity and repair ownership.

## Detail levels

| Level | Typical work | Required depth |
|---|---|---|
| `lite` | UI, copy, presentation, narrow reversible bugfix | Happy path, regression, scope, and claimed compatibility |
| `standard` | Normal product feature or behavior bugfix | Happy path, relevant validation/auth/failure/compatibility |
| `high` | Actual money movement, privilege/trust-boundary change, sensitive-data flow, risky migration, public compatibility promise, distributed state, or irreversible effect | Full relevant failure, concurrency, idempotency, rollback, and observability |

A keyword such as “login”, “identity”, or “security” does not by itself select `high`. Select `high` when the change actually crosses the relevant boundary or makes the corresponding promise.

## Gate R — Requirements

Run for a complete three-artifact spec. PASS only when:

- scope, actors, outcome, out-of-scope, and baseline are explicit;
- repository statements are evidenced or labeled assumptions;
- stable REQ/AC IDs are unique at definition sites;
- every behavior-changing AC is atomic, observable, deterministic, and verifiable;
- terms affecting states, units, money, time, or errors are unambiguous when used;
- relevant validation, authorization, dependency failure, duplicate/retry, and concurrency behavior is covered;
- requirements contain behavior and constraints without hidden implementation preference;
- compatibility is explicit and testable when claimed;
- no P0/P1 finding remains open.

For a lite change, combine drafting and review when the evidence and decision boundary are clear.

## Gate D — Design

Run when a separate design artifact is useful. PASS only when:

- the approved requirements revision is recorded;
- every behavior-changing AC has one explicit disposition row mapping to DES IDs or justified `N/A`;
- design does not change approved behavior;
- repository paths, symbols, schemas, and existing behavior are verified;
- state, transaction, uniqueness, concurrency, retry, timeout, recovery, security, privacy, rollout, rollback, and migration are covered when relevant;
- alternatives exist only for material choices;
- testing covers critical risks without speculative infrastructure;
- no P0/P1 finding remains open.

## Gate T — Tasks

Run when an implementation plan or executor input is needed. PASS only when:

- upstream requirement/design revisions are recorded when those artifacts exist;
- every AC maps to a task and verification item;
- ordinary tasks have non-empty Requirements and Design mappings;
- tasks are scoped, ordered, independently verifiable, and acyclic;
- verifier blocks follow `references/tasks-standard.md` and contain no operator mutation;
- required migration, observability, rollback, and documentation work is represented when relevant;
- planning tasks remain unchecked/`todo` with empty completion evidence;
- no P0/P1 finding remains open.

A task's Stop conditions heading is optional. Add it when a real decision boundary or evidence-dependent halt exists.

## Gate F — Final Integrity

Run for `standard`/`high` work, resumed or externally executed specs, or an explicit user request. A small lite spec can omit it when the same risks are absent.

PASS only when:

- requirements, design, and tasks agree on actors, states, contracts, compatibility, and external effects;
- duplicate or overlapping behavior, design ownership, and task scope is either removed or explicitly distinguished;
- `unit`, `mock`, `contract`, `integration`, `sandbox`, `live`, and `unverified` evidence are distinguished when evidence affects acceptance;
- mock-only evidence is not presented as provider, live, or production evidence;
- repository, provider, and completion claims have evidence or are labeled assumptions/unverified;
- no acceptance-affecting placeholder, TODO, TBD, or invented symbol remains;
- verifier commands do not claim more than they prove;
- `spec-audit.md` has a Final Integrity Review with exactly one `<!-- SPEC-GATE: FINAL=PASS -->` marker;
- `spec-state.json` has matching revisions, input hashes, and `gates.final=PASS`;
- no P0/P1 finding remains open.

The deterministic linter checks structure and produces candidate passages. It does not prove semantic conflict absence, true duplicate absence, mock sufficiency, or verifier overclaiming; the agent must inspect those candidates.

## Repair

1. Record material findings before editing.
2. Repair the earliest artifact that owns the defect.
3. Invalidate downstream checks when behavior, IDs, traceability, or evidence changes.
4. Re-run affected checks; use full revalidation after P0/P1 or behavior/ID/traceability changes.
5. Stop when an unresolved product decision or missing evidence requires user input. Do not keep adding repair rounds or defensive gates to make an unresolved decision appear complete.

## Explicit non-failures

- An opening `SPEC-GATE: <GATE>=PENDING` marker followed by one closing `PASS` marker;
- Inapplicable sections marked `N/A — <reason>`;
- repeated ID references in traceability tables;
- absent canary percentages or soak days when staged rollout was not requested;
- absent human approval pauses in autonomous mode;
- absent Stop conditions for tasks without a decision boundary;
- short lite artifacts that meet their applicable criteria.

