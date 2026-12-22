"""Run the private state CLI in disposable, independent local directories."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/peter-the-tailor/scripts/preferences.py"
PIN = "a" * 64


class Settings(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def run_tool(self, action="show", value=None, kind="profile", context="work", ok=True, consent=True):
        args = [sys.executable, "-I", "-S", "-B", str(SCRIPT), str(self.root), context, kind, action]
        if consent and action not in ("show", "export"):
            args.append("--consent")
        result = subprocess.run(args, input=json.dumps(value).encode(), capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0 if ok else 2, result.stdout)
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout)

    def test_opt_in_and_validation(self):
        self.assertFalse(self.run_tool()["stored"])
        self.run_tool("replace", {"cost": "ask"}, ok=False, consent=False)
        self.run_tool("replace", {"language": "DEMO-CREDENTIAL"}, ok=False)
        self.run_tool("replace", {"notes": "never keep this"}, ok=False)
        self.run_tool("append", {"snapshot": "real location"}, "history", ok=False)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_optional_offer_is_not_action_consent(self):
        self.run_tool("replace", {"options": "quiet"}, consent=False, ok=False)
        self.assertFalse(self.run_tool()["stored"])
        for choice in ("quiet", "offer"):
            self.run_tool("replace", {"options": choice})
            self.assertEqual(self.run_tool()["data"], {"options": choice})
            self.assertFalse(self.run_tool(kind="history")["stored"])
        self.run_tool("replace", {"options": "auto-report"}, ok=False)
        self.assertEqual(self.run_tool()["data"], {"options": "offer"})

    def test_refit_is_scoped_and_never_records_feedback(self):
        self.run_tool("replace", {"refit": "on-request"}, consent=False, ok=False)
        self.assertEqual(list(self.root.iterdir()), [])
        for mode in ("on-request", "suggest"):
            settings = {"options": "quiet", "refit": mode, "detail": "brief"}
            self.run_tool("replace", settings)
            self.assertEqual(self.run_tool()["data"], settings)
            self.assertFalse(self.run_tool(context="personal")["stored"])
            self.assertFalse(self.run_tool(kind="history")["stored"])
        for invalid in ({"refit": "auto-edit"}, {"feedback_count": 2}, {"feedback": "raw"}):
            self.run_tool("replace", invalid, ok=False)
            self.assertEqual(self.run_tool()["data"], settings)
        self.run_tool("reset")
        self.assertEqual(self.run_tool()["data"], {})

    def test_storage_inside_candidate_is_rejected(self):
        (self.root / "SKILL.md").write_bytes(b"Candidate")
        self.root = self.root / "nested"
        self.root.mkdir(mode=0o700)
        self.run_tool("replace", {"cost": "ask"}, ok=False)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_context_and_store_isolation(self):
        private = {"cost": "ask", "promotion": "user-selected"}
        self.run_tool("replace", private, context="personal")
        self.assertEqual(self.run_tool()["data"], {})
        self.run_tool("replace", {"cost": "free-only"})
        self.run_tool("replace", {"language": "ko"})
        record = {"snapshot": PIN, "eligibility": "hold", "value": "conditional"}
        self.run_tool("append", record, "history")
        record["value"] = "skip"
        self.run_tool("replace", [record], "history")
        self.run_tool("reset")
        self.assertEqual(self.run_tool()["data"], {})
        self.assertEqual(self.run_tool("export", kind="history")["data"], [record])
        self.run_tool("delete", kind="history")
        self.assertFalse(self.run_tool(kind="history")["stored"])
        self.assertEqual(self.run_tool(context="personal")["data"], private)
        self.run_tool("delete")
        self.assertFalse(self.run_tool()["stored"])

    def test_invalid_format_is_never_read_replaced_or_deleted(self):
        path = self.root / "peter-work-profile.json"
        for version in (True, 1.0, "1", 2):
            original = json.dumps(dict(format=version, context="work", kind="profile",
                                       data={"language": "ko"})).encode()
            path.write_bytes(original)
            for action in ("show", "replace", "reset", "delete"):
                with self.subTest(version=version, action=action):
                    self.run_tool(action, {"language": "en"}, ok=False)
                    self.assertEqual(path.read_bytes(), original)

    def test_unrecognized_and_linked_state_untouched(self):
        file = self.root / "peter-work-profile.json"
        file.write_bytes(b"unrelated")
        self.run_tool("delete", ok=False)
        self.assertEqual(file.read_bytes(), b"unrelated")
        file.unlink()
        self.run_tool("replace", {"access": "local-only"})
        try:
            os.link(file, self.root / "linked")
        except OSError:
            self.skipTest("hard links unavailable")
        self.run_tool("delete", ok=False)
        self.assertTrue(file.is_file())


if __name__ == "__main__":
    unittest.main()
