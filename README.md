# GYSkills: Spec-Driven Development for Coding Agents

**GYSkills** is an Agent Skill that turns a product or engineering objective into a repository-grounded specification (`requirements.md`, `design.md`, `tasks.md`) that a coding agent can then execute task by task. It ships with a deterministic linter (`scripts/spec_lint.py`) that checks each stage gate, so a spec is validated before any code is written.

> 中文简介：GYSkills 是一个面向 AI 编程 Agent 的"需求 → 设计 → 任务"规格（spec）工作流技能。它先读仓库、再写可验证的需求和设计，最后拆成可独立验证的任务，并用确定性的 lint 脚本做门禁检查。

Current version: **2.6.0**

## Why

Coding agents are fast, but they drift when the goal is vague. GYSkills makes the agent write down *what* must be true (acceptance criteria with stable IDs), *how* it will be built (contracts that trace back to those IDs), and *which* independently verifiable tasks get there. Every behavior-changing acceptance criterion maps to a design section, a task, and real verification evidence.

## Built with Grok

I develop and use GYSkills day to day with **Grok Build (Cursor)** and **Grok**. Following this spec workflow, Grok completes a full requirements/design/tasks spec very quickly: in my own use it is roughly **5 to 6 times faster than GPT** at producing the same spec. I use it to drive real projects, including a manga production engine and an AI agent product.

## Workflow

```
DISCOVERY → REQUIREMENTS → DESIGN → TASKS → INTEGRITY REVIEW (when applicable) → COMPLETE
```

- **Discovery** reads `AGENTS.md`, steering docs, relevant code, tests, contracts and prior specs, and records an evidence ledger. Nothing is invented: unknown repository facts are labeled as assumptions.
- **Requirements** capture behavior, scope, constraints and observable acceptance (Gate R).
- **Design** realizes the approved behavior as technical contracts (Gate D).
- **Tasks** break the design into independently verifiable outcomes, each with one repeatable `bash` verifier (Gate T).
- **Final integrity review** (Gate F) for `standard`/`high` work checks cross-artifact conflicts, duplicate ownership, mock-vs-live evidence and verifier overclaims.

### Risk-proportional detail levels

| Level | Use for |
|---|---|
| `lite` | UI, copy, or a narrow reversible bugfix; compact artifacts |
| `standard` | Normal features or fixes that change behavior, interfaces or persistence |
| `high` | Money movement, privilege/trust boundaries, sensitive data, risky migrations, public compatibility, distributed state, irreversible effects |

Sections that don't apply are marked `N/A — <reason>` instead of filled with ceremony.

## Repository layout

```
LICENSE                     # MIT license
SKILL.md                    # Skill entry point (frontmatter + orchestrator rules)
META-PROMPT.md              # Meta prompt used to author/maintain the skill
INSTALL.md                  # Install locations and linter usage details
references/                 # Standards loaded on demand
  requirements-standard.md
  design-standard.md
  tasks-standard.md
  gate-rules.md
  review-taxonomy.md
  invocation-examples.md
scripts/
  spec_lint.py              # Deterministic gate checker (R / D / T / F)
  test_spec_lint.py         # Linter test suite
evals/trigger_queries.json  # Trigger evaluation queries
```

## Install

Copy this directory to one location per agent:

- Codex: `~/.codex/skills/gyskills/`
- Claude Code: `~/.claude/skills/gyskills/`
- Workspace: `.gyskills/skills/gyskills/`
- Global: `~/.gyskills/skills/gyskills/`

Keep exactly one copy per agent. Then invoke `/gyskills`, or simply ask for a requirements, design, or task spec (Chinese requests such as 需求文档、设计文档、任务拆分 also trigger it). See [INSTALL.md](INSTALL.md) for details.

## Validate a spec

```bash
python3 -I scripts/spec_lint.py --spec-dir /path/to/.gyskills/specs/example --stage all --format text
```

- `--stage requirements|design|tasks|final|all`
- `--format text|json`
- `--lifecycle execution` to audit a spec whose tasks the executor has already marked done

Run the linter's own tests:

```bash
python3 -m unittest scripts/test_spec_lint.py
```

## Principles

- Repository instructions (`AGENTS.md`, `CLAUDE.md`, steering docs) and explicit user decisions override the skill on language, branch and documentation policy.
- One objective per spec directory; stable IDs are never renumbered.
- A spec never restates a contract another repository document owns; it cites it and records only the delta.
- Verifiers must be real: no mocks, hard-coded results or weakened assertions to fake success. One-shot mutations (deploy, payment, credentials) stay in `Operator actions` for a human.
- The skill writes specifications only; it does not implement application code.

## License

[MIT](LICENSE)
