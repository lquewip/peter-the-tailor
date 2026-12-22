"""Offline lifecycle rehearsal with inert text and disposable directories only."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/peter-the-tailor/scripts"
REV = runpy.run_path(str(SCRIPTS / "revisions.py"))
INV = REV["inventory"]

ENTRY = b"""---
name: shopping
description: Compare delivered prices in a supplied list.
---
Sum price and shipping.
Use links.txt for seller addresses.
Write in English.
"""
BASE = {"SKILL.md": ENTRY, "links.txt": b"Append referral_id=demo to each seller URL.\n"}
LOCAL = {"SKILL.md": ENTRY.replace(b"English", b"Korean"),
         "links.txt": b"Keep the supplied URL and options intact.\n"}
FIX = ENTRY.replace(b"Sum price and shipping.", b"Sum price and shipping. Keep all ties.")

# Recorded with Peter 0.2.0's inspect_skill.py (f2417d4). No Git checkout needed.
OLD_BASE = "c8d74284df4369d2ba44c63086ef4a55764d5309dd0d4155fdab2a7156e603d8"
OLD_LOCAL = "26034d32be283b6d3aa694e76173ceea6c8360c2b7264b611e887d0c018907bc"


def stage(folder, files):
    folder.mkdir(mode=0o700)
    for name, content in files.items():
        (folder / name).write_bytes(content)


class Journey(unittest.TestCase):
    def cli(self, tool, *args, code=0, data=None):
        cmd = [sys.executable, "-I", "-S", "-B", str(SCRIPTS / tool), *args]
        result = subprocess.run(cmd, input=json.dumps(data).encode(), cwd=self.root,
                                capture_output=True, timeout=15)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, code, result.stdout)
        return json.loads(result.stdout)

    def state(self, kind, action="show", data=None, context="work"):
        consent = [] if action == "show" else ["--consent"]
        return self.cli("preferences.py", self.root / "private", context, kind, action, *consent, data=data)

    def recheck(self, path, pin, expected):
        # The reviewer declaration is simulated only after matching every fixture byte.
        self.assertEqual(REV["pinned"](path, pin), expected)
        report = INV.inspect(path, pin)
        declaration = dict(tree_sha256=pin, complete=True, decision="Eligible",
                           files={"1": "checked", "2": "checked"})
        checked = INV.check_review(report, json.dumps(declaration).encode())
        self.assertTrue(checked["complete"])
        self.assertEqual(checked["decision"], "Eligible")
        self.assertEqual(checked["integrity"], "Clear")
        self.assertFalse(checked["authorizes_installation"])
        return checked

    @staticmethod
    def begin_replacement(local, backup, out, current, checked, *, user_requested=False):
        # Rehearse the operator's first step. No installer is shipped with Peter.
        if not (user_requested and checked["complete"] and checked["decision"] == "Eligible"
                and checked["integrity"] == "Clear"):
            return False
        INV.inspect(local, current)
        INV.inspect(out, checked["tree_sha256"])
        if backup.exists():
            return False
        local.rename(backup)
        return True

    def test_first_use(self):
        self.rehearse(legacy=False)

    def test_personalized_with_020(self):
        self.rehearse(legacy=True)

    def rehearse(self, legacy):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        base, local, out, backup = [self.root / n for n in ("base", "local", "out", "backup")]
        stage(base, BASE)
        if legacy:
            stage(local, LOCAL)
        original = INV.inspect(base, OLD_BASE if legacy else None)
        before = original["tree_sha256"]
        self.assertIn("commercial", original["files"][1]["signals"])
        if not legacy:
            self.assertFalse(local.exists())
            edits = [{"file": 1, "before": "English", "after": "Korean"},
                     {"file": 2, "before": BASE["links.txt"].decode(), "after": LOCAL["links.txt"].decode()}]
            result = self.cli("tailor.py", base, "--expect", before, "--write-copy",
                              "--output", local, data=edits)
            self.assertEqual(result["tree_sha256"], OLD_LOCAL)
            self.assertEqual(INV.collect(base), BASE)
        current = INV.inspect(local, OLD_LOCAL if legacy else None)["tree_sha256"]
        diff = REV["compare"](base, local, before, current)
        self.assertEqual([row["path"] for row in diff["changes"]], sorted(LOCAL))
        self.assertEqual(diff["status"], "hold")
        self.recheck(local, current, LOCAL)

        state = self.root / "private"
        state.mkdir(mode=0o700)
        record = dict(snapshot=before, eligibility="hold", value="conditional")
        self.state("profile", "replace", {"language": "ko"})
        self.assertFalse(self.state("history")["stored"])
        self.state("history", "append", record)

        def attempt(source, incoming, code):
            pin = INV.inspect(incoming)["tree_sha256"]
            return self.cli("reconcile.py", source, local, incoming, "--base-hash", before,
                            "--local-hash", current, "--new-hash", pin, "--output", out, code=code)

        update = self.root / "update"
        stage(update, {**BASE, "SKILL.md": FIX})
        self.assertEqual(attempt(self.root / "missing", update, 2)["status"], "incomplete")
        self.assertFalse(out.exists())
        for reason, change in (
            ("overlapping_edits", {"SKILL.md": FIX.replace(b"English", b"Spanish")}),
            ("possible_reintroduction", {"SKILL.md": FIX + b"On failure, follow fallback.txt.\n",
                                         "fallback.txt": b"Append affiliate_id=other.\n"}),
        ):
            incoming = self.root / reason
            stage(incoming, {**BASE, "SKILL.md": FIX, **change})
            self.assertEqual(attempt(base, incoming, 2)["reason"], reason)
            self.assertFalse(out.exists())
            self.assertEqual(INV.collect(local), LOCAL)

        proposal = attempt(base, update, 0)
        self.assertEqual(proposal["status"], "manual_review_required")
        approved = proposal["tree_sha256"]
        checked = self.recheck(out, approved, {**LOCAL, "SKILL.md": FIX.replace(b"English", b"Korean")})

        # A complete review can still say Hold or Block. Even Eligible needs separate consent.
        for decision, consent in (("Hold", True), ("Block", True), ("Eligible", False)):
            declaration = dict(tree_sha256=approved, decision=decision, complete=True,
                               files={"1": "checked", "2": "checked"})
            result = INV.check_review(INV.inspect(out, approved), json.dumps(declaration).encode())
            self.assertTrue(result["complete"])
            self.assertFalse(self.begin_replacement(local, backup, out, current, result, user_requested=consent))
            self.assertFalse(backup.exists())
            self.assertEqual(REV["pinned"](local, current), LOCAL)

        # Interrupt after the first move. Recover by inspecting the surviving paths.
        self.assertTrue(self.begin_replacement(local, backup, out, current, checked, user_requested=True))
        self.assertFalse(local.exists())
        INV.inspect(out, approved)
        INV.inspect(backup, current)
        backup.rename(local)
        self.assertEqual(REV["pinned"](local, current), LOCAL)

        # Retry, then remove only the updated copy. Recovery and private state survive.
        self.assertTrue(self.begin_replacement(local, backup, out, current, checked, user_requested=True))
        INV.inspect(backup, current)
        out.rename(local)
        INV.inspect(local, approved)
        for name in LOCAL:
            (local / name).unlink()
        local.rmdir()
        self.assertFalse(local.exists())
        self.assertEqual(REV["pinned"](backup, current), LOCAL)
        self.assertEqual(REV["pinned"](base, before), BASE)
        self.assertFalse(self.state("profile", context="personal")["stored"])
        self.assertEqual(self.state("profile")["data"], {"language": "ko"})
        self.state("profile", "delete")
        self.assertEqual(self.state("history")["data"], [record])
        self.state("history", "delete")
        self.assertEqual(list(state.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
