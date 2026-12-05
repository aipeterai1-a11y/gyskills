# Tasks Standard

Use this template for tasks that will be executed or handed to another developer. Keep fewer, outcome-oriented tasks when splitting would only create paperwork. For `lite`, omit the dependency graph, parallel waves, and optional headings when the work is naturally serial and has no decision boundary.

````markdown
# Implementation Plan: <spec title>

<!-- SPEC-REVISION: TASKS=<integer> -->
<!-- BASED-ON: REQUIREMENTS=<revision>; DESIGN=<revision> -->
<!-- SPEC-GATE: TASKS=PENDING -->

## Planning principles
- Detail level: lite | standard | high
- Implementation strategy:
- Testing strategy:
- Migration/rollout strategy: (only when migration or rollout is in scope; use deterministic evidence and a concrete rollback)
- Parallelization constraints:

## Tasks

- [ ] TASK-<DOMAIN>-001 — <outcome-oriented title>
  - Status: todo
  - Priority: P0 | P1 | P2 | P3 (optional when priority is already clear from order)
  - Depends-On: []
  - Requirements: [AC-<DOMAIN>-001-A]
  - Design: [DES-<DOMAIN>-001]
  - Verification: [TEST-<DOMAIN>-001]
  - Risk: Critical | High | Medium | Low (optional when risk does not change the task contract)
  - Evidence level: unit | mock | contract | integration | sandbox | live | unverified (only when evidence level affects acceptance)

  ### Objective
  <One independently verifiable outcome.>

  ### Allowed scope
  - <modules/files/contracts that may change>

  ### Excluded scope
  - <nearby work that must not be pulled in, when scope boundaries need recording>

  ### Implementation contract
  1. <required behavior/change>
  2. <required behavior/change>
  3. <compatibility requirement>

  ### Verification
  - Positive:
  - Negative: (include when validation/auth matter)
  - Failure/retry: (include when external/side effects exist; else `N/A`)
  - Concurrency/idempotency: (include when double-submit can corrupt state; else `N/A`)
  - Regression:

  ### Commands or evidence
  ```bash
  <concrete repeatable verification commands; no placeholders or operator mutations>
  ```

  ### Operator actions (when one-shot or external mutation exists)
  N/A — no one-shot or externally mutating action is required.

  When required, record build, commit, deploy, cutover, payment, credential,
  destructive, or other one-shot actions here as instructions. This section is
  never executed by the task verifier and must preserve any required user
  authorization boundary.

  ### Stop conditions (optional)
  - Stop and raise a spec change if <condition>.

  ### Completion evidence
  - Commit/patch:
  - Files changed:
  - Commands and exit codes:
  - ACs verified:
  - Residual risks:

## Checkpoints (optional)

Add a checkpoint only when a deterministic evidence check adds value beyond the task verifiers. Do not add one solely to create another approval step.

- [ ] TASK-GATE-001 — <automated checkpoint title>
  - Status: todo
  - Kind: checkpoint
  - Depends-On: [TASK-...]
  - Requirements: [AC-...]
  - Design: [DES-...]
  - Verification: [TEST-...]
  - Artifact validation: [requirements.md, design.md, tasks.md]

  ### Objective
  <One deterministic checkpoint outcome.>

  ### Allowed scope
  - <evidence and verification surfaces only>

  ### Excluded scope
  - <implementation or operator mutations>

  ### Implementation contract
  1. Collect and evaluate the required automated evidence.

  ### Verification
  - Positive:
  - Regression:

  ### Commands or evidence
  ```bash
  <concrete repeatable checkpoint commands; no placeholders or operator mutations>
  ```

  ### Operator actions
  N/A — checkpoints do not perform operator mutations.

  ### Stop conditions (optional)
  - Stop if the checkpoint cannot produce deterministic evidence.

  ### Completion evidence
  - Commit/patch:
  - Files changed:
  - Commands and exit codes:
  - ACs verified:
  - Residual risks:

Checkpoint tasks run **automated** verification or deterministic evidence collection.
They are not human waiting rooms, calendar soaks, or “remember to flip the flag in two weeks”.

## Coverage matrix (recommended when there are multiple ACs)
| AC ID | Design IDs | Task IDs | Test IDs | Coverage status |
|---|---|---|---|---|

## Dependency graph (optional for naturally serial work)
```json
{
  "tasks": {
    "TASK-X-001": {"depends_on": []},
    "TASK-X-002": {"depends_on": ["TASK-X-001"]}
  },
  "parallel_waves": [
    ["TASK-X-001"],
    ["TASK-X-002"]
  ]
}
```

## Tasks validation
- Review cycles (when a review was performed):
- AC coverage:
- Orphan tasks:
- Dependency cycles:
- Unsafe parallel conflicts:
- Ceremony tasks removed:
- P0 open:
- P1 open:
- Gate T result: PASS | FAIL
- Upstream changes made:

<!-- SPEC-GATE: TASKS=PASS -->
````

## Task rules

- Use outcome-oriented tasks, not role-oriented buckets such as “backend work”.
- Split work when a task crosses unrelated domains, has multiple independently shippable outcomes, or cannot be verified in isolation.
- Prefer **fewer, thicker** tasks when split would only create paperwork.
- Keep setup, behavior, tests, migration, observability, and rollout in dependency order.
- Include tests near the behavior they validate.
- Do not pre-check tasks or write `Status: done` during planning.
- A final quality gate does not replace targeted verification in earlier tasks.
- `### Commands or evidence` is an executor contract: use exactly one
  triple-backtick `bash` block containing concrete commands that are safe to
  re-run. Do not use tilde fences, placeholders, commit/build/deploy/cutover
  mutations, or prose-only evidence in that block.
- Put one-shot or externally mutating instructions in `### Operator actions`.
  The verifier never runs that section; authorization still belongs to the
  operator executing the task.
- Parallel tasks must not modify the same critical contract unless an explicit merge order exists.
- Every task must reference at least one approved AC and design element, except pure gate tasks, which must reference the artifacts they validate.
- `Evidence level` is required when a task claims external, provider, real-artifact, or production compatibility evidence; omit it for purely local behavior.
- Do not create tasks whose only purpose is calendar waiting or deferred human enablement.
- Production deploy / real payment / credential change / destructive drop stay out of scope unless the user put them in scope; when in scope, require explicit authorization language tied to evidence, not soak days.

## Lite profile shortcuts

For `lite`:

- 3–12 tasks is often enough;
- concurrency/idempotency lines may be `N/A` on most tasks;
- a single final `TASK-GATE-001` automated check can replace multiple ceremonial gates;
- skip parallel_waves complexity when work is naturally serial.
