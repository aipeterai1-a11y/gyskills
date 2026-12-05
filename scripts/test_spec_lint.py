import importlib.util
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("spec_lint.py")
TASKS_STANDARD = Path(__file__).parent.parent / "references" / "tasks-standard.md"


class SpecLintExecutionContractTest(unittest.TestCase):
    def write_spec(
        self,
        root: Path,
        *,
        checked: bool = False,
        status: str = "todo",
        commands: str = "```bash\nprintf 'ok\\n'\n```",
        evidence: str = "",
        state_revision: int = 1,
    ) -> None:
        (root / "requirements.md").write_text(
            "\n".join(
                [
                    "# Requirements",
                    "<!-- SPEC-REVISION: REQUIREMENTS=1 -->",
                    "### REQ-TEST-001 — Contract",
                    "#### AC-TEST-001-A — Observable result",
                    "The verifier returns success.",
                    "<!-- SPEC-GATE: REQUIREMENTS=PASS -->",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        (root / "design.md").write_text(
            "\n".join(
                [
                    "# Design",
                    "<!-- SPEC-REVISION: DESIGN=1 -->",
                    "<!-- BASED-ON: REQUIREMENTS=1 -->",
                    "## 2. Requirements disposition summary",
                    "| AC ID | Design IDs | Disposition | Notes |",
                    "|---|---|---|---|",
                    "| AC-TEST-001-A | DES-TEST-001 | Covered | Contract mapping |",
                    "### DES-TEST-001 — Contract",
                    "Covers AC-TEST-001-A.",
                    "<!-- SPEC-GATE: DESIGN=PASS -->",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        box = "x" if checked else " "
        evidence_values = evidence or "\n".join(
            [
                "  - Commit/patch:",
                "  - Files changed:",
                "  - Commands and exit codes:",
                "  - ACs verified:",
                "  - Residual risks:",
            ]
        )
        (root / "tasks.md").write_text(
            "\n".join(
                [
                    "# Tasks",
                    "<!-- SPEC-REVISION: TASKS=1 -->",
                    "<!-- BASED-ON: REQUIREMENTS=1; DESIGN=1 -->",
                    f"- [{box}] TASK-TEST-001 — Verify contract",
                    f"  - Status: {status}",
                    "  - Depends-On: []",
                    "  - Requirements: [AC-TEST-001-A]",
                    "  - Design: [DES-TEST-001]",
                    "  - Verification: [TEST-TEST-001]",
                    "",
                    "  ### Commands or evidence",
                    commands,
                    "",
                    "  ### Stop conditions",
                    "  - Stop on a contract mismatch.",
                    "",
                    "  ### Completion evidence",
                    evidence_values,
                    "",
                    "<!-- SPEC-GATE: TASKS=PASS -->",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        completed = ["TASK-TEST-001"] if checked else []
        state = {
            "revisions": {"requirements": 1, "design": 1, "tasks": state_revision},
            "gates": {"requirements": "PASS", "design": "PASS", "tasks": "PASS"},
            "implementation_status": "COMPLETE" if checked else "NOT_STARTED",
            "implementation_progress": {
                "completed_tasks": completed,
                "remaining_tasks": 0 if checked else 1,
            },
        }
        (root / "spec-state.json").write_text(json.dumps(state), encoding="utf-8")

    def lint(self, root: Path, lifecycle: str = "planning") -> tuple[int, dict]:
        process = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--spec-dir",
                str(root),
                "--stage",
                "tasks",
                "--lifecycle",
                lifecycle,
                "--format",
                "json",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        return process.returncode, json.loads(process.stdout)

    def lint_stage(self, root: Path, stage: str) -> tuple[int, dict]:
        process = subprocess.run(
            [sys.executable, str(SCRIPT), "--spec-dir", str(root), "--stage", stage, "--format", "json"],
            check=False, capture_output=True, text=True,
        )
        return process.returncode, json.loads(process.stdout)

    @staticmethod
    def finalize(root: Path, *, audit_marker: str = "PASS", final_gate: str = "PASS") -> None:
        hashes = {}
        for name in ("requirements", "design", "tasks"):
            hashes[name] = "sha256:" + hashlib.sha256((root / f"{name}.md").read_bytes()).hexdigest()
        (root / "spec-audit.md").write_text(
            "## Final Integrity Review\n"
            "- Input revisions: requirements=1, design=1, tasks=1\n"
            "- Input hashes: recorded\n"
            "- Context conflicts: 0\n"
            "- Duplicate behavior groups: 0\n"
            "- Duplicate ownership groups: 0\n"
            "- Mock/fake evidence gaps: 0\n"
            "- Unsupported claims: 0\n"
            "- Verifier overclaims: 0\n"
            "- P0 open: 0\n"
            "- P1 open: 0\n"
            "- Review cycles: 1\n"
            f"<!-- SPEC-GATE: FINAL={audit_marker} -->\n",
            encoding="utf-8",
        )
        state = json.loads((root / "spec-state.json").read_text(encoding="utf-8"))
        state["gates"]["final"] = final_gate
        state["final_review"] = {
            "revisions": {"requirements": 1, "design": 1, "tasks": 1},
            "input_hashes": {f"{name}.md": digest for name, digest in hashes.items()},
            "context_conflicts": 0,
            "duplicate_behavior_groups": 0,
            "duplicate_ownership_groups": 0,
            "mock_evidence_gaps": 0,
            "unsupported_claims": 0,
            "verifier_overclaims": 0,
            "open_p0": 0,
            "open_p1": 0,
            "review_cycles": 1,
        }
        (root / "spec-state.json").write_text(json.dumps(state), encoding="utf-8")

    @staticmethod
    def codes(payload: dict) -> set[str]:
        return {finding["code"] for finding in payload["findings"]}

    def test_valid_planning_spec_passes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)

            exit_code, payload = self.lint(root)

        self.assertEqual(0, exit_code)
        self.assertTrue(payload["passed"])

    def test_tilde_fence_fails_gate_t(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root, commands="~~~bash\nprintf 'bad\\n'\n~~~")

            exit_code, payload = self.lint(root)

        self.assertEqual(1, exit_code)
        self.assertIn("TASK_COMMAND_FENCE_UNSUPPORTED", self.codes(payload))

    def test_template_pending_marker_followed_by_pass_is_accepted(self):
        # 模板开头写 PENDING、结尾写 PASS；按模板生成的文档必须能通过。
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            path = root / "requirements.md"
            text = path.read_text(encoding="utf-8")
            path.write_text(
                text.replace("# Requirements\n", "# Requirements\n<!-- SPEC-GATE: REQUIREMENTS=PENDING -->\n", 1),
                encoding="utf-8",
            )

            exit_code, payload = self.lint(root)

        self.assertEqual(0, exit_code, payload["findings"])
        self.assertNotIn("GATE_NOT_PASS", self.codes(payload))

    def test_invalid_gate_marker_sequences_fail(self):
        cases = {
            "pending after pass": "<!-- SPEC-GATE: REQUIREMENTS=PASS -->\n<!-- SPEC-GATE: REQUIREMENTS=PENDING -->",
            "fail before pass": "<!-- SPEC-GATE: REQUIREMENTS=FAIL -->\n<!-- SPEC-GATE: REQUIREMENTS=PASS -->",
            "double pass": "<!-- SPEC-GATE: REQUIREMENTS=PASS -->\n<!-- SPEC-GATE: REQUIREMENTS=PASS -->",
        }
        for label, markers in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                self.write_spec(root)
                path = root / "requirements.md"
                text = path.read_text(encoding="utf-8")
                path.write_text(text.replace("<!-- SPEC-GATE: REQUIREMENTS=PASS -->", markers), encoding="utf-8")

                exit_code, payload = self.lint(root)

            self.assertEqual(1, exit_code)
            self.assertIn("GATE_NOT_PASS", self.codes(payload))

    def test_read_only_git_subcommands_are_not_operator_mutations(self):
        commands = (
            "```bash\n"
            "git merge-base --is-ancestor HEAD HEAD\n"
            "git tag -l 'v*'\n"
            "git -C . merge-tree --write-tree HEAD HEAD\n"
            "git log --merges -1\n"
            "```"
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root, commands=commands)

            exit_code, payload = self.lint(root)

        self.assertEqual(0, exit_code, payload["findings"])
        self.assertNotIn("TASK_COMMAND_OPERATOR_MUTATION", self.codes(payload))

    def test_git_writes_after_global_options_are_operator_mutations(self):
        for command in ("git -C . commit -m x", "git tag v9.9.9", "git merge HEAD", "docker compose -f a.yml up -d"):
            with self.subTest(command), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                self.write_spec(root, commands=f"```bash\n{command}\n```")

                exit_code, payload = self.lint(root)

            self.assertEqual(1, exit_code)
            self.assertIn("TASK_COMMAND_OPERATOR_MUTATION", self.codes(payload))

    def test_missing_empty_unclosed_and_non_bash_blocks_fail_gate_t(self):
        cases = {
            "run the test manually": "TASK_COMMAND_BLOCK_MISSING",
            "```bash\n\n```": "TASK_COMMAND_BLOCK_EMPTY",
            "```bash\nprintf 'open\\n'": "TASK_COMMAND_FENCE_UNCLOSED",
            "```sh\nprintf 'wrong language\\n'\n```": "TASK_COMMAND_LANGUAGE",
        }
        for commands, expected_code in cases.items():
            with self.subTest(expected_code=expected_code):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    self.write_spec(root, commands=commands)

                    exit_code, payload = self.lint(root)

                self.assertEqual(1, exit_code)
                self.assertIn(expected_code, self.codes(payload))

    def test_placeholder_and_operator_mutation_fail_gate_t(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root, commands="```bash\ngit commit -m <message>\n```")

            exit_code, payload = self.lint(root)

        self.assertEqual(1, exit_code)
        self.assertIn("TASK_COMMAND_PLACEHOLDER", self.codes(payload))
        self.assertIn("TASK_COMMAND_OPERATOR_MUTATION", self.codes(payload))

    def test_explicit_file_http_and_inline_interpreter_mutations_fail_gate_t(self):
        commands = "```bash\nrm -f tmp.txt\ncurl -X POST https://example.test\npython3 -c \"open('x','w').write('x')\"\n```"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root, commands=commands)
            exit_code, payload = self.lint(root)
        self.assertEqual(1, exit_code)
        self.assertIn("TASK_COMMAND_OPERATOR_MUTATION", self.codes(payload))

    def test_empty_design_mapping_fails_gate_t(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            tasks = (root / "tasks.md").read_text(encoding="utf-8").replace("Design: [DES-TEST-001]", "Design: []")
            (root / "tasks.md").write_text(tasks, encoding="utf-8")
            exit_code, payload = self.lint(root)
        self.assertEqual(1, exit_code)
        self.assertIn("TASK_DESIGN_EMPTY", self.codes(payload))

    def test_final_stage_requires_audit_and_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            exit_code, payload = self.lint_stage(root, "final")
        self.assertEqual(1, exit_code)
        self.assertIn("FINAL_AUDIT_MISSING", self.codes(payload))
        self.assertIn("FINAL_STATE_GATE_MISMATCH", self.codes(payload))

    def test_all_stage_does_not_require_unrequested_final_review(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            exit_code, payload = self.lint_stage(root, "all")

        self.assertEqual(0, exit_code)
        self.assertTrue(payload["passed"])
        self.assertNotIn("FINAL_AUDIT_MISSING", self.codes(payload))

    def test_all_stage_fails_closed_for_partial_final_review_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            (root / "spec-audit.md").write_text("## Final Integrity Review\n", encoding="utf-8")
            exit_code, payload = self.lint_stage(root, "all")

        self.assertEqual(1, exit_code)
        self.assertIn("FINAL_GATE_NOT_PASS", self.codes(payload))

    def test_all_stage_allows_non_final_audit_notes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            (root / "spec-audit.md").write_text("## Requirements Review\n- No blocking findings.\n", encoding="utf-8")
            exit_code, payload = self.lint_stage(root, "all")

        self.assertEqual(0, exit_code)
        self.assertTrue(payload["passed"])

    def test_all_stage_requires_final_review_for_standard_detail(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            requirements = (root / "requirements.md").read_text(encoding="utf-8")
            requirements = requirements.replace("# Requirements\n", "# Requirements\n- Detail level: standard\n")
            (root / "requirements.md").write_text(requirements, encoding="utf-8")
            exit_code, payload = self.lint_stage(root, "all")

        self.assertEqual(1, exit_code)
        self.assertIn("FINAL_AUDIT_MISSING", self.codes(payload))

    def test_requirements_stage_supports_a_requirements_only_request(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "requirements.md").write_text(
                "\n".join(
                    [
                        "# Requirements",
                        "<!-- SPEC-REVISION: REQUIREMENTS=1 -->",
                        "## REQ-TEST-001 — Contract",
                        "### AC-TEST-001-A — Observable result",
                        "The result is observable.",
                        "<!-- SPEC-GATE: REQUIREMENTS=PASS -->",
                    ]
                ),
                encoding="utf-8",
            )
            exit_code, payload = self.lint_stage(root, "requirements")

        self.assertEqual(0, exit_code)
        self.assertTrue(payload["passed"])

    def test_final_stage_passes_with_matching_audit_and_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            self.finalize(root)
            exit_code, payload = self.lint_stage(root, "final")
        self.assertEqual(0, exit_code)
        self.assertTrue(payload["passed"])
        self.assertIn("input_hashes", payload["index"])

    def test_final_stage_fails_after_artifact_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            self.finalize(root)
            (root / "tasks.md").write_text((root / "tasks.md").read_text(encoding="utf-8") + "\n", encoding="utf-8")
            exit_code, payload = self.lint_stage(root, "final")
        self.assertEqual(1, exit_code)
        self.assertIn("FINAL_INPUT_HASH_MISMATCH", self.codes(payload))

    def test_execution_lifecycle_accepts_consistent_completed_task(self):
        evidence = "\n".join(
            [
                "  - Commit/patch: abc123",
                "  - Files changed: app.py",
                "  - Commands and exit codes: test exit 0",
                "  - ACs verified: AC-TEST-001-A",
                "  - Residual risks: None",
            ]
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root, checked=True, status="done", evidence=evidence)

            exit_code, payload = self.lint(root, lifecycle="execution")

        self.assertEqual(0, exit_code)
        self.assertTrue(payload["passed"])

    def test_execution_lifecycle_rejects_status_and_state_mismatch(self):
        evidence = "  - Result: complete"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(
                root,
                checked=True,
                status="todo",
                evidence=evidence,
                state_revision=2,
            )

            exit_code, payload = self.lint(root, lifecycle="execution")

        self.assertEqual(1, exit_code)
        self.assertIn("TASK_STATUS_MISMATCH", self.codes(payload))
        self.assertIn("STATE_REVISION_MISMATCH", self.codes(payload))

    def test_template_outer_fence_allows_nested_bash_and_json_fences(self):
        text = TASKS_STANDARD.read_text(encoding="utf-8")

        self.assertIn("````markdown", text)
        self.assertIn("  ```bash", text)
        self.assertIn("```json", text)
        self.assertIn("\n````\n\n## Task rules", text)

    def test_stop_conditions_are_optional(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            tasks = (root / "tasks.md").read_text(encoding="utf-8")
            tasks = tasks.replace("\n  ### Stop conditions\n  - Stop on a contract mismatch.\n", "\n")
            (root / "tasks.md").write_text(tasks, encoding="utf-8")
            exit_code, payload = self.lint(root)

        self.assertEqual(0, exit_code)
        self.assertNotIn("NO_STOP_CONDITIONS", self.codes(payload))

    @unittest.skipUnless(os.environ.get("EXECUTE_SPEC_TASKS_SCRIPT"), "executor script not provided")
    def test_generated_task_is_parseable_by_execute_spec_plan(self):
        executor_path = Path(os.environ["EXECUTE_SPEC_TASKS_SCRIPT"])
        spec = importlib.util.spec_from_file_location("execute_spec_tasks", executor_path)
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_spec(root)
            _, tasks = module.parse_file(str(root / "tasks.md"))

        self.assertEqual(1, len(tasks))
        self.assertTrue(tasks[0].has_commands_section)
        self.assertIsNone(tasks[0].commands_parse_error)
        self.assertEqual("printf 'ok\\n'", tasks[0].commands)


if __name__ == "__main__":
    unittest.main()
