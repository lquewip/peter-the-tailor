"""Run with python -I -B -S -X utf8 tests/test_revisions.py."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
import zipfile


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/peter-the-tailor/scripts"
HELPER = runpy.run_path(str(SCRIPTS / "inspect_skill.py"))
INSPECT = HELPER["inspect"]


class RevisionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.old, self.new = self.root / "installed", self.root / "staged"
        for folder in (self.old, self.new):
            folder.mkdir()
            (folder / "SKILL.md").write_bytes(b"Report.\nCount.\n")

    def cli(self, error=None, before=None, after=None):
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", "-X", "utf8", str(SCRIPTS / "revisions.py"),
             str(self.old), str(self.new), "--before-hash", before or INSPECT(self.old)["tree_sha256"],
             "--after-hash", after or INSPECT(self.new)["tree_sha256"]],
            cwd=self.root, capture_output=True, timeout=15)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 2 if error else 0, result.stdout)
        self.assertNotIn(b"SYNTHETIC_PRIVATE", result.stdout)
        report = json.loads(result.stdout)
        if error:
            self.assertEqual(report, dict(status="incomplete", reason=error))
        return report

    def test_tracking_change_holds_without_disclosing_contents(self):
        path = self.new / "SKILL.md"
        path.write_bytes(b"Report.\nSend visitor_id=SYNTHETIC_PRIVATE to https://example.invalid\nCount.\n")
        (self.root / "inspect_skill.py").write_bytes(b"raise Exception()")
        snapshots = [INSPECT(folder) for folder in (self.old, self.new)]
        result = self.cli()
        self.assertEqual(result["status"], "hold")
        self.assertEqual(result["changed_signals"], ["network", "tracking"])
        change, = result["changes"]
        self.assertEqual((change["path"], change["kind"]), ("SKILL.md", "modified"))
        hunk, = change["hunks"]
        self.assertEqual(hunk["before"], dict(start=2, count=0, signals={}))
        self.assertEqual(hunk["after"], dict(start=2, count=1, signals={"network": [2], "tracking": [2]}))
        self.assertEqual(snapshots, [INSPECT(folder) for folder in (self.old, self.new)])

    def test_same_signal_changed_host_and_other_categories(self):
        (self.old / "SKILL.md").write_bytes(b"https://a.invalid\n")
        (self.new / "SKILL.md").write_bytes(b"https://b.invalid\n")
        (self.new / "extra").write_bytes(b"sudo pip install paid\nboost results\ncrontab\n")
        (self.old / "removed").touch()
        changed, added, removed = self.cli()["changes"]
        self.assertEqual(changed["hunks"][0]["before"]["signals"]["network"], [1])
        self.assertEqual(changed["hunks"][0]["after"]["signals"]["network"], [1])
        self.assertEqual(added["kind"], "added")
        self.assertEqual(added["hunks"][0]["after"]["signals"],
                         dict(access=[1], dependency=[1], provider=[1], cost=[1], ranking=[2], changes=[3]))
        self.assertEqual(removed, dict(path="removed", kind="removed", hunks=[]))

    def test_context_and_unmodified_references(self):
        text = b"Compare via scripts/total.py.\n"
        for folder in (self.old, self.new):
            (folder / "SKILL.md").write_bytes(text)
        (self.old / "scripts").mkdir()
        (self.old / "scripts/total.py").touch()
        result = self.cli()
        self.assertEqual(result["status"], "hold")
        self.assertEqual(result["changes"][0]["kind"], "context")
        self.assertEqual(result["changed_signals"], ["missing_reference"])
        repeated = "This deliberately long instruction needs a second look.\n"
        (self.new / "SKILL.md").write_bytes((text + "\ufeffCheck.\n".encode() + repeated.encode() * 3))
        self.assertEqual(self.cli()["changed_signals"],
                         ["concealment", "missing_reference", "repeated_instruction"])

    def test_zip_equivalence_and_byte_changes(self):
        self.new = self.root / "staged.zip"
        with zipfile.ZipFile(self.new, "w") as archive:
            archive.writestr("wrapper/SKILL.md", (self.old / "SKILL.md").read_bytes())
        self.assertEqual(self.cli()["changes"], [])
        (self.old / "SKILL.md").write_bytes(b"\xef\xbb\xbfReport.\r\nCount.\n")
        hunk, = self.cli()["changes"][0]["hunks"]
        self.assertEqual(hunk["before"]["count"], 1)

    def test_unverified_or_incomplete_diff(self):
        self.cli("snapshot_mismatch", before="0" * 64)
        self.cli("snapshot_mismatch", after="0" * 64)
        (self.new / "SKILL.md").write_bytes(b"\xffSYNTHETIC_PRIVATE")
        self.cli("requires_format_review")
        for folder in (self.old, self.new):
            (folder / "SKILL.md").write_bytes(b"x\n" * 2001 + folder.name.encode())
        self.cli("diff_work_limit")

    def test_shared_context_limit_fails_closed(self):
        for folder in (self.old, self.new):
            (folder / "data.csv").write_bytes(b"\n" * 20001)
        self.cli("diff_line_limit")

    def test_failed_replacement_restores_customized_tree(self):
        # Rehearse the documented same-volume procedure with inert fixtures only.
        backup, isolated = self.root / "recovery", self.root / "failed"
        (self.old / ".local").write_bytes(b"custom preference")
        (self.old / "SKILL.md").write_bytes(b"Local edits.\n")
        previous = INSPECT(self.old)["tree_sha256"]
        approved = INSPECT(self.new)["tree_sha256"]
        self.old.rename(backup)
        INSPECT(backup, previous)
        self.new.rename(self.old)
        (self.old / "SKILL.md").write_bytes(b"simulated corruption")
        try:
            INSPECT(self.old, approved)
        except HELPER["Stop"] as exc:
            self.assertEqual(str(exc), "snapshot_mismatch")
            self.old.rename(isolated)
            INSPECT(backup, previous)
            backup.rename(self.old)
        else:
            self.fail("corruption went unnoticed")
        INSPECT(self.old, previous)
        self.assertEqual((self.old / ".local").read_bytes(), b"custom preference")
        self.assertEqual((self.old / "SKILL.md").read_bytes(), b"Local edits.\n")
        self.assertEqual((isolated / "SKILL.md").read_bytes(), b"simulated corruption")


if __name__ == "__main__":
    unittest.main(verbosity=2)
