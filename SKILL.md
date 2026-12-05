---
name: gyskills
description: Use when creating, refining, auditing, or decomposing a software objective into repository-grounded requirements.md, design.md, and tasks.md with proportional traceability and validation. Trigger for acceptance criteria, architecture/design review, task planning, GYSkills Specs, or Chinese requests mentioning 需求文档、需求验证、设计文档、设计审查、任务拆分、任务验证、spec. Do not use for implementing one already-approved task.
metadata:
  version: "2.6.0"
  workflow: "requirements-first-risk-proportional-integrity"
  compatibility: "Designed for Agent Skills-compatible coding agents with repository read/write access; works best in GYSkills workspaces."
---

# GYSkills — Spec Workflow Orchestrator

Convert a product or engineering objective into a repository-grounded specification. This skill creates or refines specification artifacts; it does not implement application code.

## Choose the smallest complete mode

Select detail from the actual effect of the change, not from keywords alone:

- `lite`: UI, copy, presentation, or a narrow reversible bugfix. Keep the three core artifacts compact and combine drafting/review when no decision boundary is crossed.
- `standard`: a normal feature or bugfix that changes product behavior, interfaces, or persistence.
- `high`: an actual money movement, privilege or trust-boundary change, privacy-sensitive data flow, migration with data-loss risk, public compatibility promise, distributed state, or irreversible side effect.

Use `standard` when a login or identity-related change only fixes a local flow and does not alter authorization, secrets, or sensitive-data exposure. Mark sections `N/A — <reason>` when the relevant risk does not exist.

The default mode is autonomous. An approval pause is an explicit user choice for a decision boundary, not a default for every gate. Human authorization remains necessary immediately before irreversible external actions owned by the user.

## Outputs and validation

For a complete spec, write:

- `requirements.md` — behavior, constraints, scope, and observable acceptance;
- `design.md` — the approved behavior's technical realization and contracts;
- `tasks.md` — independently verifiable implementation outcomes;
- `spec-audit.md` and `spec-state.json` only when a final integrity review, resumable execution, or an existing workspace already uses those records.

Do not add `final-integrity.md` or a final implementation task. The three core artifacts are the source of truth; an audit/state file records validation metadata rather than new requirements.

If the user requests only one artifact or a review of an existing artifact, produce only that scope and run the corresponding lint stage. Do not create empty downstream documents just to satisfy a template.

Every behavior-changing AC has a stable ID and verification evidence; when design/tasks are in scope, map it to the corresponding design and task. Stable IDs are unique at definition sites and are not renumbered when unaffected. Tasks begin unchecked with `Status: todo`; executor-owned progress is preserved when refining an in-progress spec.

## Workflow

Use the following order when the work needs all three artifacts:

`DISCOVERY → REQUIREMENTS → DESIGN → TASKS → INTEGRITY REVIEW (when applicable) → COMPLETE`

Discovery must read applicable `AGENTS.md`, steering documents, relevant implementation/tests/contracts, and prior specs. Record a compact evidence ledger, repository revision when available, scope/non-goals, open decisions, and the selected detail level. Label unavailable repository facts as assumptions; never invent files, symbols, endpoints, schemas, dependencies, or provider behavior.

## Precedence and context hygiene

- Repository instructions (`AGENTS.md`, `CLAUDE.md`, project skills, steering documents) and explicit user decisions override this skill on language, branch/worktree policy, documentation location, and commit rules. This skill only defines spec structure and validation.
- Write spec prose in the language the repository instructions or the user require. Keep machine-read tokens in English exactly as the templates show: `SPEC-REVISION`, `BASED-ON`, `SPEC-GATE`, ID prefixes, `Status: todo`, field names such as `Depends-On`/`Requirements`/`Design`/`Verification`, and the section headings `Requirements disposition summary`, `Commands or evidence`, `Completion evidence`, and `Final Integrity Review`.
- A spec does not restate a contract that a repository document already owns. Cite the owning document (path and section or stable anchor) and record only the delta, the decision, and the acceptance evidence. Two documents must never hold competing versions of one rule.
- Each spec covers one objective in its own directory. A new objective, such as the next upstream release, gets a new spec ID and directory; do not reopen a completed or executed spec to retarget it. Read prior specs as evidence only, and state explicitly which of their decisions still apply.
- IDs are unique within one spec. When a new spec cites an ID from a prior spec, qualify it with the spec ID (for example `tokenrouter-0.4.1-upgrade:AC-PAY-001-A`).
- Record a user decision once, in the requirements decisions table, with its source. Downstream artifacts reference the decision ID instead of restating it. An open decision is never written as an accepted contract.

Each artifact is generated from approved upstream evidence, then checked for structural validity and semantic drift before the next artifact is treated as approved. A lite change may combine generation and review in one pass. If a finding changes behavior, IDs, traceability, or a technical contract, repair the earliest affected artifact and revalidate downstream artifacts. Clarity-only edits need only the affected check.

Read only the reference needed for the current work: `references/requirements-standard.md`, `references/design-standard.md`, `references/tasks-standard.md`, `references/gate-rules.md`, `references/review-taxonomy.md`, or `references/invocation-examples.md`. The templates are menus; do not copy inapplicable sections.

## Gates

Gate R, D, and T are the core checks for a complete three-artifact spec. They verify, respectively, observable requirements, design fidelity/feasibility, and executable task coverage. They are validation results, not automatic user-approval pauses.

Run the final integrity review for `standard`/`high` work, resumed or externally executed specs, or whenever the user asks for it. It checks cross-artifact actor/state/contract conflicts, duplicate behavior or ownership, mock/fake/live evidence boundaries, unsupported claims, acceptance-affecting placeholders, and verifier overclaims. For a small `lite` spec, omit it unless those risks are present.

The final review uses the deterministic index first and then targeted source inspection. Record material findings in `spec-audit.md` before repairing them. Set `<!-- SPEC-GATE: FINAL=PASS -->` and matching `spec-state.json` revisions/hashes only after Gate F actually passes. The machine check cannot prove semantic conflict absence, duplicate behavior absence, mock sufficiency, or verifier overclaiming by itself; the agent review supplies that evidence.

Use (paths are relative to this skill's base directory, not the repository; resolve them before running from a repository working directory):

```bash
python3 -I <skill-base-dir>/scripts/spec_lint.py --spec-dir <spec-directory> --stage requirements|design|tasks|final|all --format text|json
```

`--stage all` runs the core R/D/T checks. It requires Gate F for a requirements document marked `standard` or `high`, or when `spec-audit.md` contains a Final Integrity Review section/marker or `spec-state.json` contains final-review data; a partial final record fails closed. A `lite` spec, ordinary repair notes, and resumable state do not trigger Gate F. `--stage final` explicitly requires the audit/state/hash contract. `--lifecycle execution` validates executor-owned task progress; planning remains pristine.

Task verifier blocks must be one concrete, repeatable triple-backtick `bash` block. Keep build, commit, deploy, cutover, payment, credential, destructive, and other one-shot mutations in `Operator actions`; never use a verifier, mock, hardcoded result, swallowed error, or weakened assertion to create apparent success.

## Risk-proportional contracts

Specify validation, authorization, duplicate/retry, concurrency, timeout, recovery, observability, compatibility, migration, activation, and rollback only when the actual path has that risk or makes that promise. Do not add calendar waits, forgotten feature-flag steps, invented canary ladders, human review queues, or full idempotency matrices for pure presentation. If activation or rollback is in scope, define a deterministic evidence gate and an executable rollback; otherwise mark it `N/A`.

## Completion

Complete when the selected artifacts pass their applicable core checks, all material integrity findings are resolved or explicitly accepted with rationale, and the stated verification evidence is real. Report the spec directory, detail level, applicable gate results, assumptions, material decisions, changed files, final-review status when used, and the next implementation action. Do not claim application implementation is complete or mark planning tasks done.

