# GYSkills

Install as either:

- Workspace: `.gyskills/skills/gyskills/`
- Global: `~/.gyskills/skills/gyskills/`
- Codex skills: `~/.codex/skills/gyskills/`
- Claude Code: `~/.claude/skills/gyskills/` (a symlink to the Codex copy keeps one source of truth)

Keep exactly one copy per agent. Older copies with the same `name` (for example a stale `~/.gyskills/skills/gyskills/`) give an agent two conflicting rule sets; remove or archive them.

Then invoke `/gyskills` or describe a requirements/design/tasks specification workflow.

GYSkills produces three core specification files:

- `requirements.md` for behavior, scope, constraints, and observable acceptance;
- `design.md` for the technical realization and contracts;
- `tasks.md` for independently verifiable implementation outcomes.

`spec-audit.md` and `spec-state.json` are conditional records for a final integrity review, resumable execution, or an existing spec that already uses them. They are not mandatory ceremony for every small spec.

When a request is limited to one artifact, generate and lint only that artifact; do not create empty downstream files.

## Validation

Run the core checks:

```bash
python3 -I scripts/spec_lint.py --spec-dir /path/to/.gyskills/specs/example --stage all --format text
```

Run it from the skill directory, or pass the script's absolute path. Templates start with a `PENDING` gate marker and end with `PASS`; the linter accepts that sequence and rejects `FAIL`, a duplicate `PASS`, or `PENDING` after `PASS`.

`--stage all` checks Gates R, D, and T. A requirements document marked `standard` or `high`, or a final-review section/record, also triggers Gate F and fails on an incomplete final record. A `lite` spec, ordinary repair notes, and resumable state do not trigger Gate F. Use `--stage final` when final review is explicitly required.

Use `--lifecycle execution` when auditing a spec whose executor has already marked tasks done; the default `planning` mode requires pristine unchecked tasks.

## Detail levels

- `lite`: compact, reversible work; combine phases where no decision boundary exists.
- `standard`: normal behavior, interface, or persistence changes.
- `high`: actual money, privilege/trust boundary, sensitive data, risky migration, public compatibility, distributed state, or irreversible effects.

