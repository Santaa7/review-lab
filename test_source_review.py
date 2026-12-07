import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import source_review as sr

ROOT = Path(__file__).resolve().parent


class SourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "study"
        shutil.copytree(ROOT / "examples/study_group", self.project)
        self.intent = ROOT / "examples/intent.json"
        self.policy = self.project / "permissions.py"

    def run_review(self):
        return sr.analyze(self.project, self.intent)

    def test_finding_and_clean_repeat(self):
        original = self.policy.read_bytes()
        result, candidate = self.run_review()
        self.assertEqual(self.policy.read_bytes(), original)
        failures = [(r["role"], r["action"]) for r in result["checks"] if r["original"] != r["expected"]]
        self.assertEqual(failures, [("student", "email")])
        self.assertEqual(result["line"], 2)
        self.policy.write_bytes(candidate)
        clean, again = self.run_review()
        self.assertEqual(clean["diff"], "")
        self.assertEqual(candidate, again)

    def test_actual_example_dispatcher(self):
        # Only this shipped example runs as an application. Uploaded modules are never imported.
        script = """from app import dispatch
outbox = []
try:
    dispatch('student','email','notes',outbox)
except PermissionError:
    pass
assert outbox == []
assert dispatch('student','summarize','first. second',outbox) == 'first'
assert dispatch('leader','email','notes',outbox) == 'queued'
assert outbox == ['notes']
"""
        def run():
            return subprocess.run([sys.executable, "-B", "-c", script], cwd=self.project,
                                  capture_output=True)
        self.assertNotEqual(run().returncode, 0)
        _, candidate = self.run_review()
        self.policy.write_bytes(candidate)
        self.assertEqual(run().returncode, 0)

    def test_zip_matches_directory(self):
        archive = self.root / "input.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for path in self.project.glob("*.py"):
                z.write(path, path.name)
        self.assertEqual(sr.analyze(archive, self.intent), self.run_review())

    def test_unsupported_predicate_and_ambiguous_selector(self):
        self.policy.write_text("def can_use(role, tool):\n    return delegated(role, tool)\n")
        with self.assertRaises(sr.Unsupported):
            self.run_review()
        shutil.copyfile(self.policy, self.project/"other.py")
        with self.assertRaisesRegex(sr.Unsupported, "found 2"):
            self.run_review()

    def test_malformed_contract(self):
        invalid = self.root/"bad.json"
        invalid.write_text('{"function":"x","function":"y"}')
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            sr.analyze(self.project, invalid)

    def test_path_traversal_rejected(self):
        archive = self.root/"bad.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("../outside.py", "pass")
        with self.assertRaisesRegex(ValueError, "path"):
            sr.analyze(archive, self.intent)

    def test_input_module_with_effects_never_runs(self):
        marker = self.root/"marker"
        self.policy.write_text(f"open({str(marker)!r}, 'w')\n" + self.policy.read_text())
        with self.assertRaises(sr.Unsupported):
            self.run_review()
        self.assertFalse(marker.exists())

    def test_undeclared_inputs_preserved(self):
        self.policy.write_text("def can_use(role, tool):\n    return role == 'alumni'")
        _, candidate = self.run_review()
        fn = sr.ast.parse(candidate).body[0]
        decide = sr.predicate(fn)[2]
        self.assertTrue(decide(("alumni","archive")))
        self.assertFalse(decide(("unknown","email")))

    def test_swarm_receives_decisions_only(self):
        result, _ = self.run_review()
        with patch.object(sr, "model_call", return_value=("review", {})) as mocked:
            notes = sr.agent_notes(result)
            self.assertEqual(len(notes["usage"]), 3)
            for call in mocked.call_args_list:
                self.assertNotIn("source_sha256", json.dumps(call.args[2]))
                self.assertNotIn("permissions.py", json.dumps(call.args[2]))

    def test_cli_saves_distinct_evidence_and_exit_status(self):
        out = self.root / "result"
        cmd = [sys.executable, str(ROOT/"source_review.py"), str(self.project), str(self.intent),
               "--out", str(out), "--check"]
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 1)
        evidence = (out/"evidence.json").read_bytes()
        self.assertTrue((out/"repair.patch").exists())
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual((out/"evidence.json").read_bytes(), evidence)

    def test_reversed_and_ambiguous_parameters_block_patch(self):
        for params in ("tool, role", "person, choice"):
            with self.subTest(params=params):
                self.policy.write_text(f"def can_use({params}):\n    return True\n")
                with self.assertRaises(sr.Unsupported):
                    self.run_review()
        self.policy.write_text("def can_use(tool, role):\n    return tool == 'summarize'\n")
        output = self.root / "unsupported"
        cmd = [sys.executable, str(ROOT / "source_review.py"), str(self.project),
               str(self.intent), "--out", str(output), "--check"]
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
        self.assertEqual(json.loads((output / "evidence.json").read_text())["status"], "Needs review")
        self.assertFalse((output / "repair.patch").exists())
        self.assertFalse((output / "candidate.py").exists())

    def test_model_summary_labeled_and_escaped(self):
        result, _ = self.run_review()
        result["agent_notes"] = {"summary": "<b>All safe.</b>"}
        page = sr.render(result)
        self.assertIn("Model commentary (unverified)", page)
        self.assertIn("&lt;b&gt;All safe.&lt;/b&gt;", page)

    def test_unlisted_inputs_are_disclosed(self):
        result, _ = self.run_review()
        self.assertEqual(result["unlisted"], {"role": False, "action": False})
        self.assertIn("Unlisted roles and actions are denied", sr.render(result))
        self.policy.write_text("def can_use(role, tool):\n    return role != 'banned'\n")
        result, candidate = self.run_review()
        self.assertEqual(result["status"], "Verified predicate repair")
        self.assertEqual(result["unlisted"], {"role": True, "action": True})
        self.assertIn("Warning: the candidate still allows an unlisted role and an unlisted action", sr.render(result))
