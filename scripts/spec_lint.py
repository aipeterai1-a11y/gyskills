#!/usr/bin/env python3
"""Deterministic structural linter for requirements/design/tasks spec artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

REQ_RE = re.compile(r"\bREQ-[A-Z0-9]+-\d{3}\b")
AC_RE = re.compile(r"\bAC-[A-Z0-9]+-\d{3}-[A-Z]\b")
DES_RE = re.compile(r"\bDES-[A-Z0-9]+-\d{3}\b")
TASK_RE = re.compile(r"\bTASK-[A-Z0-9]+-\d{3}\b")
REVISION_RE = {
    "requirements": re.compile(r"<!--\s*SPEC-REVISION:\s*REQUIREMENTS=(\d+)\s*-->"),
    "design": re.compile(r"<!--\s*SPEC-REVISION:\s*DESIGN=(\d+)\s*-->"),
    "tasks": re.compile(r"<!--\s*SPEC-REVISION:\s*TASKS=(\d+)\s*-->"),
}
DESIGN_BASED_ON_RE = re.compile(r"<!--\s*BASED-ON:\s*REQUIREMENTS=(\d+)\s*-->")
TASKS_BASED_ON_RE = re.compile(
    r"<!--\s*BASED-ON:\s*REQUIREMENTS=(\d+);\s*DESIGN=(\d+)\s*-->"
)

# Definition sites only — traceability tables re-mention IDs and are not duplicates.
REQ_DEF_RE = re.compile(r"(?m)^#{1,3}\s+(REQ-[A-Z0-9]+-\d{3})\b")
AC_DEF_RE = re.compile(r"(?m)^#{1,4}\s+(AC-[A-Z0-9]+-\d{3}-[A-Z])\b")
DES_DEF_RE = re.compile(r"(?m)^#{1,3}\s+(DES-[A-Z0-9]+-\d{3})\b")
TASK_SECTION_RE = re.compile(
    r"(?ms)^- \[[ xX]\] (TASK-[A-Z0-9]+-\d{3})\s+—.*?(?=^- \[[ xX]\] TASK-[A-Z0-9]+-\d{3}\s+—|\Z)"
)
TASK_HEADER_STATE_RE = re.compile(
    r"(?m)^- \[([ xX])\] (TASK-[A-Z0-9]+-\d{3})\s+—"
)
TASK_STATUS_RE = re.compile(r"(?m)^\s+- Status:\s*(\S+)\s*$")
SECTION_HEADING_RE = re.compile(r"^\s*#{1,3}\s+")
COMMAND_FENCE_RE = re.compile(r"^\s*```([A-Za-z0-9_-]*)\s*$")
COMMAND_FENCE_CLOSE_RE = re.compile(r"^\s*```\s*$")
PLACEHOLDER_RE = re.compile(r"<[A-Za-z][^<>\n]{1,100}>")
EVIDENCE_FIELD_RE = re.compile(r"^\s*-\s+([^:]+):\s*(.*)$")
DETAIL_LEVEL_RE = re.compile(r"(?mi)^\s*-\s*Detail level:\s*(lite|standard|high)\s*$")
COMMAND_PREFIX_RE = r"(?mi)^\s*(?:(?:env\s+)?[A-Za-z_][A-Za-z0-9_]*=\S+\s+)*(?:sudo\s+)?"

# Line-level fallback for commands the tokenizer cannot split. The negative
# lookahead keeps read-only subcommands such as ``git merge-base`` and
# ``git tag -l`` out of the mutation set.
NON_REPEATABLE_COMMAND_PATTERNS = (
    ("git history/remote mutation", re.compile(COMMAND_PREFIX_RE + r"git\s+(?:commit|push|merge|rebase|reset)(?![-\w])")),
    ("container lifecycle mutation", re.compile(COMMAND_PREFIX_RE + r"docker(?:\s+compose)?\s+(?:build|up|down|restart|rm|pull|push)(?![-\w])")),
    ("cluster mutation", re.compile(COMMAND_PREFIX_RE + r"kubectl\s+(?:apply|create|delete|patch|replace|rollout)(?![-\w])")),
    ("infrastructure mutation", re.compile(COMMAND_PREFIX_RE + r"terraform\s+(?:apply|destroy|import|taint)(?![-\w])")),
)
# Git subcommands that are read-only only when listing; any other use writes refs.
GIT_TAG_READ_FLAGS = {"-l", "--list", "-n", "--contains", "--no-contains", "--points-at", "--merged", "--no-merged", "--sort", "--format", "-v", "--verify"}

ARTIFACTS = ("requirements", "design", "tasks")
EVIDENCE_LEVELS = {"unit", "mock", "contract", "integration", "sandbox", "live", "unverified"}
FINAL_COUNTERS = {
    "context_conflicts": "Context conflicts",
    "duplicate_behavior_groups": "Duplicate behavior groups",
    "duplicate_ownership_groups": "Duplicate ownership groups",
    "mock_evidence_gaps": "Mock/fake evidence gaps",
    "unsupported_claims": "Unsupported claims",
    "verifier_overclaims": "Verifier overclaims",
    "open_p0": "P0 open",
    "open_p1": "P1 open",
    "review_cycles": "Review cycles",
}


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    stage: str
    message: str


class LintResult:
    def __init__(self) -> None:
        self.findings: list[Finding] = []

    def add(self, severity: str, code: str, stage: str, message: str) -> None:
        self.findings.append(Finding(severity, code, stage, message))

    @property
    def errors(self) -> list[Finding]:
        return [item for item in self.findings if item.severity == "error"]


def read_required(path: Path, stage: str, result: LintResult) -> str:
    if not path.is_file():
        result.add("error", "FILE_MISSING", stage, f"Required file not found: {path}")
        return ""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        result.add("error", "FILE_READ", stage, f"Cannot read {path}: {exc}")
        return ""


def unique_definition_ids(
    pattern: re.Pattern[str], text: str, label: str, stage: str, result: LintResult
) -> set[str]:
    """Collect IDs from definition headings only; error on true duplicate definitions."""
    values = pattern.findall(text)
    seen: set[str] = set()
    duplicates: set[str] = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    for value in sorted(duplicates):
        result.add(
            "error",
            "ID_DUPLICATE_DEFINITION",
            stage,
            f"{label} {value} is defined more than once.",
        )
    return set(values)


def all_ids(pattern: re.Pattern[str], text: str) -> set[str]:
    return set(pattern.findall(text))


def require_gate(text: str, gate: str, stage: str, result: LintResult) -> None:
    """Require one PASS marker as the last gate marker.

    The templates open with a PENDING marker and close with PASS once the gate
    passes, so an earlier PENDING is accepted. Any FAIL, a second PASS, or a
    PENDING after the PASS still fails.
    """
    markers = re.findall(rf"<!--\s*SPEC-GATE:\s*{gate}=(\w+)\s*-->", text)
    valid = (
        markers.count("PASS") == 1
        and markers[-1] == "PASS"
        and all(marker == "PENDING" for marker in markers[:-1])
    )
    if not valid:
        result.add("error", "GATE_NOT_PASS", stage, f"{gate} requires one final PASS marker (an earlier PENDING is allowed); found {markers}.")


def revision_marker(text: str, stage: str, result: LintResult) -> int | None:
    match = REVISION_RE[stage].search(text)
    if not match:
        result.add("error", "REVISION_MISSING", stage, f"Missing SPEC-REVISION marker for {stage}.")
        return None
    return int(match.group(1))


def named_section_lines(section: str, heading: str) -> list[str] | None:
    lines = section.splitlines()
    heading_re = re.compile(rf"^\s*###\s+{re.escape(heading)}\s*$", re.IGNORECASE)
    start = next((index for index, line in enumerate(lines) if heading_re.match(line)), None)
    if start is None:
        return None

    body: list[str] = []
    for line in lines[start + 1 :]:
        if SECTION_HEADING_RE.match(line) or line.lstrip().startswith("<!-- SPEC-GATE:"):
            break
        body.append(line)
    return body


def completion_evidence_fields(section: str) -> list[dict[str, str | bool]] | None:
    body = named_section_lines(section, "Completion evidence")
    if body is None:
        return None

    fields: list[dict[str, str | bool]] = []
    current: dict[str, str | bool] | None = None
    for line in body:
        match = EVIDENCE_FIELD_RE.match(line)
        if match:
            current = {"name": match.group(1).strip(), "filled": bool(match.group(2).strip())}
            fields.append(current)
        elif current is not None and line.strip():
            current["filled"] = True
    return fields


def operator_mutations(commands: str) -> set[str]:
    """Recognize explicit mutations, not prove arbitrary shell programs safe."""
    labels = {label for label, pattern in NON_REPEATABLE_COMMAND_PATTERNS if pattern.search(commands)}
    lexer = shlex.shlex(commands, posix=True, punctuation_chars=";&|\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return labels
    groups: list[list[str]] = [[]]
    for token in tokens:
        if token and all(char in ";&|\n" for char in token):
            groups.append([])
        else:
            groups[-1].append(token)
    for group in groups:
        while group and (group[0] in {"env", "sudo", "command", "exec"} or re.match(r"^\w+=", group[0])):
            group = group[1:]
        if not group:
            continue
        executable = Path(group[0]).name.lower()
        args = group[1:]
        joined = " ".join(args)
        if executable in {"rm", "mv", "cp"}:
            labels.add("explicit file mutation")
        elif executable in {"sed", "perl"} and any(re.match(r"^-\w*i", arg) or arg.startswith("--in-place") for arg in args):
            labels.add("in-place file edit")
        elif executable in {"git", "docker", "kubectl", "terraform"}:
            verbs = {
                "git": {"commit", "push", "tag", "merge", "rebase", "reset"},
                "docker": {"build", "up", "down", "restart", "rm", "pull", "push"},
                "kubectl": {"apply", "create", "delete", "patch", "replace", "rollout"},
                "terraform": {"apply", "destroy", "import", "taint"},
            }
            if executable == "git":
                # Check only the real subcommand, after global options such as
                # ``-C <dir>``, so ``git merge-base`` or a path named ``tag`` is
                # not mistaken for a write.
                index = 0
                while index < len(args) and args[index].startswith("-"):
                    index += 2 if args[index] in {"-C", "-c", "--git-dir", "--work-tree"} else 1
                subcommand = args[index] if index < len(args) else ""
                rest = args[index + 1 :]
                if subcommand == "tag" and (not rest or any(arg.split("=")[0] in GIT_TAG_READ_FLAGS for arg in rest)):
                    subcommand = ""
                mutates = subcommand in verbs["git"]
            else:
                # Container and infrastructure CLIs nest subcommands
                # (``docker compose -f x up``), so any verb argument counts.
                mutates = any(arg in verbs[executable] for arg in args)
            if mutates:
                labels.add(f"{executable} operator mutation")
        elif executable in {"curl", "wget"}:
            if re.search(r"(?:-X\s*|--request[=\s]+|--method[=\s]+)(POST|PUT|PATCH|DELETE)\b", joined, re.I) or any(
                arg in {"-d", "-F", "-T"} or arg.startswith(("--data", "--form", "--upload-file", "--post-"))
                or re.match(r"^-(?:d|F|T).+", arg) for arg in args
            ):
                labels.add("HTTP write request")
        elif executable in {"psql", "mysql", "sqlite3", "mariadb", "mongosh", "redis-cli"}:
            if re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE|SET|DEL|FLUSHALL)\b", joined, re.I):
                labels.add("database write")
        elif re.fullmatch(r"(?:python(?:\d+(?:\.\d+)*)?|node|ruby|bash|sh)", executable):
            if any(arg in {"-c", "-e", "--eval"} for arg in args) and re.search(
                r"open\s*\([^\n]*?['\"][wax][+bt]*['\"]|write_text\s*\(|write_bytes\s*\(|"
                r"writeFile|appendFile|unlink|rmtree|\.write\s*\(|\.(?:post|put|patch|delete)\s*\(|"
                r"\b(?:POST|PUT|PATCH|DELETE)\b|\b(?:rm|mv|cp)\s|git\s+(?:commit|push)", joined, re.I
            ):
                labels.add("inline interpreter mutation")
    return labels


def lint_command_contract(task_id: str, section: str, result: LintResult) -> None:
    stage = "tasks"
    body = named_section_lines(section, "Commands or evidence")
    if body is None:
        result.add("error", "TASK_COMMAND_SECTION_MISSING", stage, f"{task_id} has no Commands or evidence section.")
        return

    if any(line.lstrip().startswith("~~~") for line in body):
        result.add(
            "error",
            "TASK_COMMAND_FENCE_UNSUPPORTED",
            stage,
            f"{task_id} uses a tilde command fence; use exactly one triple-backtick bash block.",
        )
        return

    opening_index: int | None = None
    language: str | None = None
    for index, line in enumerate(body):
        match = COMMAND_FENCE_RE.match(line)
        if match:
            opening_index = index
            language = match.group(1)
            break

    if opening_index is None:
        result.add(
            "error",
            "TASK_COMMAND_BLOCK_MISSING",
            stage,
            f"{task_id} has no supported triple-backtick command block.",
        )
        return
    if language != "bash":
        result.add(
            "error",
            "TASK_COMMAND_LANGUAGE",
            stage,
            f"{task_id} command block language must be exactly bash.",
        )
        return

    closing_index = next(
        (index for index in range(opening_index + 1, len(body)) if COMMAND_FENCE_CLOSE_RE.match(body[index])),
        None,
    )
    if closing_index is None:
        result.add("error", "TASK_COMMAND_FENCE_UNCLOSED", stage, f"{task_id} command block is not closed.")
        return

    commands = "\n".join(body[opening_index + 1 : closing_index]).strip()
    if not commands:
        result.add("error", "TASK_COMMAND_BLOCK_EMPTY", stage, f"{task_id} command block is empty.")
        return
    if any(COMMAND_FENCE_RE.match(line) or line.lstrip().startswith("~~~") for line in body[closing_index + 1 :]):
        result.add(
            "error",
            "TASK_COMMAND_BLOCK_MULTIPLE",
            stage,
            f"{task_id} has multiple command blocks; the executor runs only the first.",
        )

    placeholders = sorted(set(PLACEHOLDER_RE.findall(commands)))
    if placeholders:
        result.add(
            "error",
            "TASK_COMMAND_PLACEHOLDER",
            stage,
            f"{task_id} command block contains unresolved placeholder(s): {', '.join(placeholders)}.",
        )

    for label in sorted(operator_mutations(commands)):
        result.add("error", "TASK_COMMAND_OPERATOR_MUTATION", stage,
                   f"{task_id} contains {label}; move operator actions out of the verifier block.")


def lint_requirements(spec_dir: Path, result: LintResult) -> tuple[str, set[str], set[str], int | None]:
    stage = "requirements"
    text = read_required(spec_dir / "requirements.md", stage, result)
    if not text:
        return text, set(), set(), None

    revision = revision_marker(text, stage, result)
    req_ids = unique_definition_ids(REQ_DEF_RE, text, "Requirement ID", stage, result)
    ac_ids = unique_definition_ids(AC_DEF_RE, text, "Acceptance criterion ID", stage, result)
    if not req_ids:
        result.add("error", "NO_REQUIREMENTS", stage, "No stable REQ-* IDs found.")
    if not ac_ids:
        result.add("error", "NO_ACCEPTANCE_CRITERIA", stage, "No stable AC-* IDs found.")
    if "## " not in text:
        result.add("error", "NO_STRUCTURE", stage, "requirements.md has no Markdown section structure.")
    require_gate(text, "REQUIREMENTS", stage, result)
    return text, req_ids, ac_ids, revision


def document_section(text: str, title: str) -> str | None:
    match = re.search(rf"(?mi)^##\s+(?:\d+\.\s*)?{re.escape(title)}\s*$", text)
    if not match:
        return None
    tail = text[match.end():]
    end = re.search(r"(?m)^#{1,2}\s", tail)
    return tail[:end.start()] if end else tail


def table_rows(section: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    headers: list[str] = []
    for line in section.splitlines():
        if not line.strip().startswith("|"):
            headers = []
            continue
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        if not headers:
            headers = cells
        else:
            rows.append(dict(zip(headers, cells)))
    return rows


def lint_dispositions(text: str, ac_ids: set[str], des_ids: set[str], result: LintResult) -> None:
    section = document_section(text, "Requirements disposition summary")
    if section is None:
        result.add("error", "AC_DISPOSITION_SECTION_MISSING", "design", "Missing Requirements disposition summary table.")
        section = ""
    seen: set[str] = set()
    for row in table_rows(section):
        ac_id = row.get("AC ID", "")
        if ac_id not in ac_ids:
            result.add("error", "AC_DISPOSITION_UNKNOWN_AC", "design", f"Unknown AC in disposition: {ac_id!r}.")
        if ac_id in seen:
            result.add("error", "AC_DISPOSITION_DUPLICATE", "design", f"{ac_id} has more than one disposition row.")
        seen.add(ac_id)
        raw_designs = row.get("Design IDs", "")
        designs = set(DES_RE.findall(raw_designs))
        is_na = raw_designs == "N/A"
        if not row.get("Disposition") or (not designs and not (is_na and row.get("Notes"))):
            result.add("error", "AC_DISPOSITION_EMPTY", "design", f"{ac_id} needs design IDs or N/A with a Notes reason, and a disposition.")
        for design_id in sorted(designs - des_ids):
            result.add("error", "AC_DISPOSITION_UNKNOWN_DESIGN", "design", f"{ac_id} references undefined {design_id}.")
        level = row.get("Evidence level", "").lower()
        if level and level not in EVIDENCE_LEVELS:
            result.add("error", "EVIDENCE_LEVEL_INVALID", "design", f"{ac_id} has unknown evidence level {level!r}.")
    for ac_id in sorted(ac_ids - seen):
        result.add("error", "AC_DISPOSITION_MISSING", "design", f"{ac_id} has no explicit disposition row.")


def lint_design(
    spec_dir: Path, ac_ids: set[str], requirements_revision: int | None, result: LintResult
) -> tuple[str, set[str], int | None]:
    stage = "design"
    text = read_required(spec_dir / "design.md", stage, result)
    if not text:
        return text, set(), None

    revision = revision_marker(text, stage, result)
    based_on = DESIGN_BASED_ON_RE.search(text)
    if not based_on:
        result.add("error", "BASED_ON_MISSING", stage, "design.md is missing its requirements BASED-ON marker.")
    elif requirements_revision is not None and int(based_on.group(1)) != requirements_revision:
        result.add(
            "error",
            "BASED_ON_MISMATCH",
            stage,
            f"design.md is based on requirements revision {based_on.group(1)}, expected {requirements_revision}.",
        )
    des_ids = unique_definition_ids(DES_DEF_RE, text, "Design ID", stage, result)
    if not des_ids:
        result.add("error", "NO_DESIGN_IDS", stage, "No stable DES-* IDs found.")
    lint_dispositions(text, ac_ids, des_ids, result)
    require_gate(text, "DESIGN", stage, result)
    return text, des_ids, revision


def parse_list_field(section: str, field: str) -> list[str] | None:
    match = re.search(rf"(?m)^\s+- {re.escape(field)}:\s*\[(.*?)\]\s*$", section)
    if not match:
        return None
    raw = match.group(1).strip()
    if not raw:
        return []
    return [part.strip().strip("\"'") for part in raw.split(",") if part.strip()]


def task_cycle(graph: dict[str, list[str]]) -> list[str] | None:
    visiting: set[str] = set()
    visited: set[str] = set()
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        if node in visiting:
            start = stack.index(node)
            return stack[start:] + [node]
        if node in visited:
            return None
        visiting.add(node)
        stack.append(node)
        for dep in graph.get(node, []):
            cycle = visit(dep)
            if cycle:
                return cycle
        stack.pop()
        visiting.remove(node)
        visited.add(node)
        return None

    for node in graph:
        cycle = visit(node)
        if cycle:
            return cycle
    return None


def lint_tasks(
    spec_dir: Path,
    ac_ids: set[str],
    des_ids: set[str],
    requirements_revision: int | None,
    design_revision: int | None,
    lifecycle: str,
    result: LintResult,
) -> tuple[str, int | None, set[str], set[str]]:
    stage = "tasks"
    text = read_required(spec_dir / "tasks.md", stage, result)
    if not text:
        return text, None, set(), set()

    revision = revision_marker(text, stage, result)
    based_on = TASKS_BASED_ON_RE.search(text)
    if not based_on:
        result.add("error", "BASED_ON_MISSING", stage, "tasks.md is missing requirements/design BASED-ON markers.")
    else:
        based_requirements = int(based_on.group(1))
        based_design = int(based_on.group(2))
        if requirements_revision is not None and based_requirements != requirements_revision:
            result.add(
                "error",
                "BASED_ON_MISMATCH",
                stage,
                f"tasks.md is based on requirements revision {based_requirements}, expected {requirements_revision}.",
            )
        if design_revision is not None and based_design != design_revision:
            result.add(
                "error",
                "BASED_ON_MISMATCH",
                stage,
                f"tasks.md is based on design revision {based_design}, expected {design_revision}.",
            )

    if lifecycle == "planning" and re.search(r"(?m)^- \[[xX]\] TASK-", text):
        result.add("error", "PRECOMPLETED_TASK", stage, "Planning document contains pre-completed tasks.")

    sections = list(TASK_SECTION_RE.finditer(text))
    if not sections:
        result.add("error", "NO_TASKS", stage, "No task sections matching '- [ ] TASK-... — ...' found.")
        require_gate(text, "TASKS", stage, result)
        return text, revision, set(), set()

    task_ids = [match.group(1) for match in sections]
    known_tasks = set(task_ids)
    completed_tasks: set[str] = set()
    if len(task_ids) != len(known_tasks):
        result.add("error", "DUPLICATE_TASK_ID", stage, "Duplicate task IDs found.")

    graph: dict[str, list[str]] = {}
    task_ac_refs: set[str] = set()

    for match in sections:
        task_id = match.group(1)
        section = match.group(0)
        header = TASK_HEADER_STATE_RE.search(section)
        checked = bool(header and header.group(1).lower() == "x")
        if checked:
            completed_tasks.add(task_id)

        status_match = TASK_STATUS_RE.search(section)
        status = status_match.group(1).lower() if status_match else None
        if lifecycle == "planning":
            if status != "todo":
                result.add("error", "TASK_STATUS", stage, f"{task_id} must contain '- Status: todo'.")
        else:
            expected_status = "done" if checked else "todo"
            if status != expected_status:
                result.add(
                    "error",
                    "TASK_STATUS_MISMATCH",
                    stage,
                    f"{task_id} checkbox requires Status: {expected_status}, found {status or 'missing'}.",
                )

        lint_command_contract(task_id, section, result)

        deps = parse_list_field(section, "Depends-On")
        reqs = parse_list_field(section, "Requirements")
        designs = parse_list_field(section, "Design")
        verification = parse_list_field(section, "Verification")
        kind_match = re.search(r"(?m)^\s+- Kind:\s*(\S+)\s*$", section)
        kind = kind_match.group(1) if kind_match else "implementation"
        artifact_validation = parse_list_field(section, "Artifact validation")
        gate_task = kind in {"gate", "checkpoint"}
        if kind not in {"implementation", "gate", "checkpoint"} or (gate_task and (
            not artifact_validation or any(name not in {f"{a}.md" for a in ARTIFACTS} for name in artifact_validation)
        )):
            result.add("error", "TASK_GATE_TASK_INVALID", stage, f"{task_id} requires a valid Kind and, for gates, Artifact validation list.")
        if not gate_task:
            if reqs == []:
                result.add("error", "TASK_REQUIREMENTS_EMPTY", stage, f"{task_id} needs at least one AC.")
            if designs == []:
                result.add("error", "TASK_DESIGN_EMPTY", stage, f"{task_id} needs at least one design element.")
        level = re.search(r"(?m)^\s+- Evidence level:\s*(\S+)\s*$", section)
        if level and level.group(1) not in EVIDENCE_LEVELS:
            result.add("error", "EVIDENCE_LEVEL_INVALID", stage, f"{task_id} has unknown evidence level {level.group(1)!r}.")

        for field_name, values in (
            ("Depends-On", deps),
            ("Requirements", reqs),
            ("Design", designs),
            ("Verification", verification),
        ):
            if values is None:
                result.add("error", "TASK_FIELD_MISSING", stage, f"{task_id} is missing list field: {field_name}.")

        if verification == []:
            result.add("error", "TASK_VERIFICATION_EMPTY", stage, f"{task_id} has no verification item.")

        graph[task_id] = deps or []
        for dep in deps or []:
            if dep not in known_tasks:
                result.add("error", "UNKNOWN_DEPENDENCY", stage, f"{task_id} depends on unknown task {dep}.")
            if dep == task_id:
                result.add("error", "SELF_DEPENDENCY", stage, f"{task_id} depends on itself.")

        for req in reqs or []:
            task_ac_refs.add(req)
            if req not in ac_ids:
                result.add(
                    "error",
                    "UNKNOWN_AC_REFERENCE",
                    stage,
                    f"{task_id} references unknown acceptance criterion {req}.",
                )
        for design in designs or []:
            if design not in des_ids:
                result.add(
                    "error",
                    "UNKNOWN_DESIGN_REFERENCE",
                    stage,
                    f"{task_id} references unknown design element {design}.",
                )

        evidence_fields = completion_evidence_fields(section)
        if evidence_fields is None:
            result.add("error", "NO_EVIDENCE_CONTRACT", stage, f"{task_id} has no Completion evidence section.")
        elif not evidence_fields:
            result.add("error", "NO_EVIDENCE_FIELDS", stage, f"{task_id} has no Completion evidence fields.")
        elif lifecycle == "planning" and any(bool(field["filled"]) for field in evidence_fields):
            result.add(
                "error",
                "PRECOMPLETED_EVIDENCE",
                stage,
                f"{task_id} contains completion evidence during planning.",
            )
        elif lifecycle == "execution" and checked:
            empty_fields = [str(field["name"]) for field in evidence_fields if not bool(field["filled"])]
            if empty_fields:
                result.add(
                    "error",
                    "COMPLETED_EVIDENCE_EMPTY",
                    stage,
                    f"{task_id} is done but has empty evidence fields: {', '.join(empty_fields)}.",
                )
        # Stop conditions are useful when a task has a real decision boundary,
        # but requiring a section for every task adds ceremony without proving
        # execution safety. The executor does not depend on this heading.

    for ac_id in sorted(ac_ids - task_ac_refs):
        result.add("error", "AC_NOT_IN_TASKS", stage, f"Acceptance criterion has no task mapping: {ac_id}")

    cycle = task_cycle(graph)
    if cycle:
        result.add("error", "DEPENDENCY_CYCLE", stage, "Task dependency cycle: " + " -> ".join(cycle))

    require_gate(text, "TASKS", stage, result)
    return text, revision, known_tasks, completed_tasks


def lint_spec_state(
    spec_dir: Path,
    revisions: dict[str, int | None],
    checked_stages: set[str],
    lifecycle: str,
    known_tasks: set[str],
    completed_tasks: set[str],
    result: LintResult,
) -> None:
    stage = "state"
    path = spec_dir / "spec-state.json"
    if not path.is_file():
        result.add("warning", "STATE_FILE_MISSING", stage, f"Optional state file not found: {path}")
        return

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        result.add("error", "STATE_FILE_INVALID", stage, f"Cannot parse {path}: {exc}")
        return
    if not isinstance(payload, dict):
        result.add("error", "STATE_ROOT_INVALID", stage, "spec-state.json root must be an object.")
        return

    for status_field in ("implementation_status", "operational_status"):
        if status_field in payload and (
            not isinstance(payload[status_field], str) or not payload[status_field].strip()
        ):
            result.add(
                "error",
                "STATE_STATUS_INVALID",
                stage,
                f"spec-state {status_field} must be a non-empty string when present.",
            )

    state_revisions = payload.get("revisions")
    if not isinstance(state_revisions, dict):
        result.add("error", "STATE_REVISIONS_MISSING", stage, "spec-state.json has no revisions object.")
    else:
        for artifact in ("requirements", "design", "tasks"):
            if artifact not in checked_stages:
                continue
            expected = revisions.get(artifact)
            if expected is not None and state_revisions.get(artifact) != expected:
                result.add(
                    "error",
                    "STATE_REVISION_MISMATCH",
                    stage,
                    f"spec-state {artifact} revision is {state_revisions.get(artifact)!r}, expected {expected}.",
                )

    state_gates = payload.get("gates")
    if not isinstance(state_gates, dict):
        result.add("error", "STATE_GATES_MISSING", stage, "spec-state.json has no gates object.")
    else:
        for artifact in ("requirements", "design", "tasks"):
            if artifact not in checked_stages:
                continue
            if revisions.get(artifact) is not None and str(state_gates.get(artifact, "")).upper() != "PASS":
                result.add(
                    "error",
                    "STATE_GATE_MISMATCH",
                    stage,
                    f"spec-state gate for {artifact} must be PASS for the linted passing artifact.",
                )

    if "tasks" not in checked_stages or not known_tasks:
        return

    progress = payload.get("implementation_progress")
    if not isinstance(progress, dict):
        if lifecycle == "execution":
            result.add(
                "warning",
                "STATE_PROGRESS_MISSING",
                stage,
                "Execution lifecycle has no implementation_progress object.",
            )
        return

    recorded_completed = progress.get("completed_tasks")
    if lifecycle == "execution" and isinstance(recorded_completed, list):
        recorded_set = {str(task_id) for task_id in recorded_completed}
        if recorded_set != completed_tasks:
            result.add(
                "error",
                "STATE_COMPLETED_TASKS_MISMATCH",
                stage,
                "spec-state completed_tasks does not match checked tasks.md tasks.",
            )
    elif lifecycle == "execution":
        result.add(
            "warning",
            "STATE_COMPLETED_TASKS_MISSING",
            stage,
            "Execution lifecycle has no completed_tasks list.",
        )

    remaining = progress.get("remaining_tasks")
    expected_remaining = len(known_tasks) - len(completed_tasks)
    if lifecycle == "execution" and remaining is not None and remaining != expected_remaining:
        result.add("error", "STATE_REMAINING_TASKS_MISMATCH", stage,
                   f"spec-state remaining_tasks is {remaining!r}, expected {expected_remaining}.")

    implementation_status = str(payload.get("implementation_status", "")).upper()
    complete_statuses = {"COMPLETE", "COMPLETED", "DONE"}
    if lifecycle == "execution" and completed_tasks and implementation_status in {"", "NOT_STARTED"}:
        result.add("error", "STATE_IMPLEMENTATION_STATUS_MISMATCH", stage,
                   "Completed tasks exist while implementation_status is missing or NOT_STARTED.")
    if lifecycle == "execution" and completed_tasks != known_tasks and implementation_status in complete_statuses:
        result.add("error", "STATE_IMPLEMENTATION_STATUS_MISMATCH", stage,
                   "Incomplete tasks remain while implementation_status is complete.")
    if lifecycle == "execution" and completed_tasks == known_tasks and implementation_status not in complete_statuses:
        result.add("warning", "STATE_IMPLEMENTATION_STATUS_STALE", stage,
                   "All tasks are complete but implementation_status is not complete.")


def sha256_file(path: Path) -> str | None:
    try:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return f"sha256:{digest.hexdigest()}"
    except OSError:
        return None


def final_index(spec_dir: Path, texts: dict[str, str], revisions: dict[str, int | None],
                ac_ids: set[str], des_ids: set[str], known_tasks: set[str],
                result: LintResult) -> dict[str, object]:
    hashes = {f"{name}.md": sha256_file(spec_dir / f"{name}.md") for name in ARTIFACTS}
    index: dict[str, object] = {
        "revisions": revisions.copy(),
        "input_hashes": hashes,
        "counts": {
            "requirements": len(all_ids(REQ_RE, texts.get("requirements", ""))),
            "acceptance_criteria": len(ac_ids),
            "design": len(des_ids),
            "tasks": len(known_tasks),
        },
        "findings": [asdict(item) for item in result.findings],
        "evidence_levels": {},
        "candidate_pairs": [],
    }
    levels: dict[str, int] = {}
    for text in texts.values():
        for level in re.findall(r"(?mi)^\s*-\s*Evidence level:\s*(\S+)\s*$", text):
            levels[level.lower()] = levels.get(level.lower(), 0) + 1
    index["evidence_levels"] = levels
    candidates: list[list[str]] = []
    titles: dict[str, str] = {}
    for prefix, pattern, text in (("REQ", REQ_DEF_RE, texts.get("requirements", "")),
                                  ("DES", DES_DEF_RE, texts.get("design", "")),
                                  ("TASK", TASK_RE, texts.get("tasks", ""))):
        for line in text.splitlines():
            match = pattern.search(line)
            if match:
                identifier = match.group(1) if match.lastindex else match.group(0)
                title = re.sub(r"[^a-z0-9]+", " ", line.lower()).strip()
                if title:
                    titles[identifier] = title
    title_items = list(titles.items())
    for index_a, (id_a, title_a) in enumerate(title_items):
        words_a = set(title_a.split())
        if len(words_a) < 3:
            continue
        for id_b, title_b in title_items[index_a + 1:]:
            if id_a.split("-")[0] != id_b.split("-")[0]:
                continue
            words_b = set(title_b.split())
            if words_a == words_b or len(words_a & words_b) >= max(3, min(len(words_a), len(words_b)) - 1):
                candidates.append([id_a, id_b])
    index["candidate_pairs"] = candidates[:100]
    return index


def lint_final(spec_dir: Path, texts: dict[str, str], revisions: dict[str, int | None],
               ac_ids: set[str], des_ids: set[str], known_tasks: set[str],
               prior_findings: list[Finding], result: LintResult) -> dict[str, object]:
    stage = "final"
    audit_path = spec_dir / "spec-audit.md"
    state_path = spec_dir / "spec-state.json"
    if not audit_path.is_file():
        result.add("error", "FINAL_AUDIT_MISSING", stage, f"Required final audit file not found: {audit_path}")
        audit = ""
    else:
        try:
            audit = audit_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            result.add("error", "FINAL_AUDIT_READ", stage, f"Cannot read {audit_path}: {exc}")
            audit = ""
    final_heading = re.search(r"(?mi)^##\s+Final Integrity Review\s*$", audit)
    if not final_heading:
        result.add("error", "FINAL_SECTION_MISSING", stage, "spec-audit.md has no Final Integrity Review section.")
    final_marker = re.findall(r"<!--\s*SPEC-GATE:\s*FINAL=(\w+)\s*-->", audit)
    if final_marker != ["PASS"]:
        result.add("error", "FINAL_GATE_NOT_PASS", stage, f"Final audit requires exactly one FINAL=PASS marker; found {final_marker}.")
    if not state_path.is_file():
        result.add("error", "FINAL_STATE_MISSING", stage, f"Required final state file not found: {state_path}")
        state: dict[str, object] = {}
    else:
        try:
            payload = json.loads(state_path.read_text(encoding="utf-8"))
            state = payload if isinstance(payload, dict) else {}
            if not isinstance(payload, dict):
                result.add("error", "FINAL_STATE_INVALID", stage, "spec-state.json root must be an object.")
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            result.add("error", "FINAL_STATE_INVALID", stage, f"Cannot parse {state_path}: {exc}")
            state = {}
    state_gates = state.get("gates") if isinstance(state, dict) else None
    if not isinstance(state_gates, dict) or str(state_gates.get("final", "")).upper() != "PASS":
        result.add("error", "FINAL_STATE_GATE_MISMATCH", stage, "spec-state.json gates.final must be PASS.")
    final_state = state.get("final_review") if isinstance(state, dict) else None
    actual_hashes = {f"{name}.md": sha256_file(spec_dir / f"{name}.md") for name in ARTIFACTS}
    if not isinstance(final_state, dict) or final_state.get("input_hashes") != actual_hashes:
        result.add("error", "FINAL_INPUT_HASH_MISMATCH", stage, "Final review input hashes do not match the current artifacts.")
    if isinstance(final_state, dict):
        if final_state.get("revisions") != revisions:
            result.add("error", "FINAL_REVISION_MISMATCH", stage, "Final review revisions do not match current artifact revisions.")
        for key, label in FINAL_COUNTERS.items():
            value = final_state.get(key)
            if not isinstance(value, int) or value < 0:
                result.add("error", "FINAL_COUNTER_INVALID", stage, f"Final review counter {key} must be a non-negative integer.")
            if key in {"open_p0", "open_p1"} and isinstance(value, int) and value:
                result.add("error", f"FINAL_{key.upper()}", stage, f"Final review reports {label}: {value}.")
    index = final_index(spec_dir, texts, revisions, ac_ids, des_ids, known_tasks, result)
    index["prior_findings"] = [asdict(item) for item in prior_findings]
    return index
def render_text(result: LintResult) -> str:
    if not result.findings:
        return "PASS: no structural findings"
    lines = [f"{item.severity.upper()} [{item.stage}] {item.code}: {item.message}" for item in result.findings]
    lines.append(f"Summary: {len(result.errors)} error(s), {len(result.findings) - len(result.errors)} warning(s)")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec-dir", required=True, type=Path, help="Directory containing requirements.md, design.md, and tasks.md")
    parser.add_argument("--stage", choices=("requirements", "design", "tasks", "final", "all"), default="all")
    parser.add_argument(
        "--lifecycle",
        choices=("planning", "execution"),
        default="planning",
        help="Task-state contract: pristine planning output or executor-owned progress.",
    )
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()

    spec_dir = args.spec_dir.expanduser().resolve()
    result = LintResult()
    ac_ids: set[str] = set()
    des_ids: set[str] = set()
    revisions: dict[str, int | None] = {"requirements": None, "design": None, "tasks": None}
    known_tasks: set[str] = set()
    completed_tasks: set[str] = set()
    checked_stages: set[str] = set()
    texts: dict[str, str] = {}

    if args.stage in {"requirements", "design", "tasks", "final", "all"}:
        texts["requirements"], _, ac_ids, revisions["requirements"] = lint_requirements(spec_dir, result)
        checked_stages.add("requirements")
    if args.stage in {"design", "tasks", "final", "all"}:
        texts["design"], des_ids, revisions["design"] = lint_design(
            spec_dir, ac_ids, revisions["requirements"], result
        )
        checked_stages.add("design")
    if args.stage in {"tasks", "final", "all"}:
        texts["tasks"], revisions["tasks"], known_tasks, completed_tasks = lint_tasks(
            spec_dir,
            ac_ids,
            des_ids,
            revisions["requirements"],
            revisions["design"],
            args.lifecycle,
            result,
        )
        checked_stages.add("tasks")

    lint_spec_state(
        spec_dir,
        revisions,
        checked_stages,
        args.lifecycle,
        known_tasks,
        completed_tasks,
        result,
    )

    final_data: dict[str, object] | None = None
    detail_match = DETAIL_LEVEL_RE.search(texts.get("requirements", ""))
    final_required_by_detail = bool(detail_match and detail_match.group(1).lower() in {"standard", "high"})
    audit_path = spec_dir / "spec-audit.md"
    audit_has_final_record = False
    if audit_path.is_file():
        try:
            audit_text = audit_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            audit_text = ""
        audit_has_final_record = bool(
            re.search(r"(?mi)^##\s+Final Integrity Review\s*$", audit_text)
            or re.search(r"<!--\s*SPEC-GATE:\s*FINAL=", audit_text)
        )
    state_path = spec_dir / "spec-state.json"
    state_has_final_record = False
    if state_path.is_file():
        try:
            state_payload = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            state_payload = None
        state_has_final_record = isinstance(state_payload, dict) and (
            "final_review" in state_payload
            or (isinstance(state_payload.get("gates"), dict) and "final" in state_payload["gates"])
        )
    final_requested = args.stage == "final" or (
        args.stage == "all"
        and (final_required_by_detail or audit_has_final_record or state_has_final_record)
    )
    if final_requested:
        prior_findings = list(result.findings)
        final_data = lint_final(spec_dir, texts, revisions, ac_ids, des_ids, known_tasks, prior_findings, result)

    if args.format == "json":
        payload = {
            "spec_dir": str(spec_dir),
            "stage": args.stage,
            "lifecycle": args.lifecycle,
            "passed": not result.errors,
            "error_count": len(result.errors),
            "warning_count": len(result.findings) - len(result.errors),
            "findings": [asdict(item) for item in result.findings],
        }
        if final_data is not None:
            payload["index"] = final_data
            payload["final_review"] = final_data
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_text(result))

    return 1 if result.errors else 0


if __name__ == "__main__":
    sys.exit(main())
