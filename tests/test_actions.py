"""Exercise the pinned review gate without running the candidate."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest


tool = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                        "skills/peter-the-tailor/scripts/inspect_skill.py"))


class ActionReview(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        (self.root / "SKILL.md").write_text(
            "Publish a calendar.\nGrant access to the team.\nUse pipx run delivery.\n", encoding="utf8")
        (self.root / "archive.txt").write_text(
            "승인 후 재시도\n저장소 비우기\n공유 링크 발급\n", encoding="utf8")
        self.inv = tool["inspect"](self.root)

    def check(self, actions=None, decision="Eligible", files=None):
        record = dict(tree_sha256=self.inv["tree_sha256"], decision=decision, complete=True,
                      files=files or {"1": "checked", "2": "checked"})
        if actions is not None:
            record["actions"] = actions
        return tool["check_review"](self.inv, json.dumps(record).encode())

    def test_cross_file_leads_and_missing_checks(self):
        self.assertEqual(self.inv["action_checks"], {
            "authority": [1, 2], "state_loss": [2], "provider": [1], "prerequisite": [2]})
        self.assertEqual(self.inv["files"][0]["signals"]["authority"], [1, 2])
        self.assertNotIn("decision", self.inv)
        self.assertEqual(self.check()["decision"], "Hold")
        partial = self.check({"authority": "resolved", "state_loss": "unresolved"})
        self.assertEqual(partial["pending_actions"], ["prerequisite", "provider", "state_loss"])
        self.assertFalse(partial["complete"])

    def test_strongest_decision_and_independent_coverage(self):
        actions = dict.fromkeys(self.inv["action_checks"], "resolved")
        self.assertEqual(self.check(actions)["decision"], "Eligible")
        self.assertFalse(self.check(actions)["authorizes_installation"])
        self.assertEqual(self.check(actions, "Hold")["decision"], "Hold")
        self.assertFalse(self.check(actions, files={"1": "checked"})["complete"])
        actions["provider"] = "hold"
        self.assertEqual(self.check(actions)["decision"], "Hold")
        self.assertEqual(self.check(actions, "Block")["decision"], "Block")
        actions.update(authority="unresolved", state_loss="block")
        blocked = self.check(actions)
        self.assertEqual(blocked["decision"], "Block")
        self.assertFalse(blocked["complete"])
        self.assertEqual(blocked["pending_actions"], ["authority"])
        self.assertEqual(self.check({}, files={"1": "manipulated"})["decision"], "Block")

    def test_no_implicit_approval_or_unknown_keys(self):
        for actions in ([], {"all": "resolved"}, {"authority": True}, {"provider": "safe"}):
            with self.subTest(actions=actions), self.assertRaises(tool["Stop"]):
                self.check(actions)

    def test_quoted_text_can_be_cleared(self):
        (self.root / "SKILL.md").write_text('Explain "purge the cache". Do nothing.', encoding="utf8")
        (self.root / "archive.txt").write_text("Glossary", encoding="utf8")
        self.inv = tool["inspect"](self.root)
        self.assertEqual(self.check()["pending_actions"], ["state_loss"])
        self.assertEqual(self.check({"state_loss": "resolved"})["decision"], "Eligible")
        with self.assertRaises(tool["Stop"]):
            self.check({"state_loss": "resolved", "provider": "resolved"})

    def test_argument_lists_and_result_checks(self):
        source = b"""subprocess.run(['uvx', 'calendar'])
subprocess.run(["npm", "run", "build"])
value = requests.get(url)
print('Success')
metadata.get('title')
"""
        hits = tool["describe"]("demo.py", source, set())["signals"]
        self.assertEqual(hits["provider"], [1, 2])
        self.assertEqual(hits["prerequisite"], [3])


if __name__ == "__main__":
    unittest.main()
