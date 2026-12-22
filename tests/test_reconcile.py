"""Run with python -I -B -S -X utf8 tests/test_reconcile.py."""
import json
from itertools import product
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/peter-the-tailor/scripts"
SCRIPT = SCRIPTS / "reconcile.py"
TOOL = runpy.run_path(str(SCRIPT))
INSPECT = runpy.run_path(str(SCRIPTS / "inspect_skill.py"))["inspect"]


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.base, self.local, self.new, self.output = [self.root / n for n in ("base", "local", "new", "out")]
        for folder in (self.base, self.local, self.new):
            folder.mkdir()
            (folder / "SKILL.md").write_bytes(b"English\r\nFormat\r\nOld rule\r\n")

    def cli(self, reason=None, stale=None):
        args = [sys.executable, "-I", "-B", "-S", "-X", "utf8", str(SCRIPT)]
        paths = self.base, self.local, self.new
        snapshots = [INSPECT(folder)["tree_sha256"] for folder in paths]
        args.extend(map(str, paths))
        for role, pin in zip(("base", "local", "new"), snapshots):
            args.extend((f"--{role}-hash", "0" * 64 if stale == role else pin))
        args.extend(("--output", str(self.output)))
        existed = self.output.exists()
        result = subprocess.run(args, cwd=self.root, capture_output=True, timeout=15)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 2 if reason else 0, result.stdout)
        self.assertNotIn(b"SYNTHETIC_PRIVATE", result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(snapshots, [INSPECT(folder)["tree_sha256"] for folder in paths])
        if reason:
            self.assertEqual(report["reason"], reason)
            self.assertEqual(self.output.exists(), existed)
        else:
            self.assertEqual(report["status"], "manual_review_required")
            INSPECT(self.output, report["tree_sha256"])
        return report

    def test_disjoint_edits_and_file_selection(self):
        (self.local / "SKILL.md").write_bytes("한국어\r\nFormat\r\nOld rule\r\n".encode())
        (self.new / "SKILL.md").write_bytes(b"English\r\nFormat\r\nFixed rule\r\n")
        (self.local / ".preference").write_bytes(b"choice")
        (self.new / "references").mkdir()
        (self.new / "references/fix.md").write_bytes(b"fix")
        for folder in (self.base, self.new):
            (folder / "removed").write_bytes(b"obsolete")
        for folder in (self.local, self.new):
            (folder / "agreed").write_bytes(b"agree")
        (self.root / "revisions.py").write_bytes(b"raise Exception()")
        self.cli()
        self.assertEqual((self.output / "SKILL.md").read_bytes(), "한국어\r\nFormat\r\nFixed rule\r\n".encode())
        self.assertEqual((self.output / ".preference").read_bytes(), b"choice")
        self.assertEqual((self.output / "references/fix.md").read_bytes(), b"fix")
        self.assertEqual((self.output / "agreed").read_bytes(), b"agree")
        self.assertFalse((self.output / "removed").exists())

    def test_zip_input_and_identical_edit(self):
        self.new = self.root / "upstream.zip"
        with zipfile.ZipFile(self.new, "w") as z:
            z.writestr("wrapper/SKILL.md", b"English\r\nShared\r\nOld rule\r\nExtra")
        (self.local / "SKILL.md").write_bytes(b"English\r\nShared\r\nOld rule\r\n")
        self.cli()
        self.assertEqual((self.output / "SKILL.md").read_bytes(), b"English\r\nShared\r\nOld rule\r\nExtra")

    def test_overlaps_and_conflicting_insertions(self):
        for suffix in (b"", b"English\r\n"):
            for folder in (self.local, self.new):
                (folder / "SKILL.md").write_bytes(folder.name.encode() + b"\n" + suffix + b"Format\r\nOld rule\r\n")
            report = self.cli("overlapping_edits")
            self.assertEqual(report["status"], "conflict")
            self.assertEqual(report["base_line"], 1)

    def test_shared_insertion_grouped_with_adjacent_changes(self):
        (self.base / "SKILL.md").write_bytes(b"English\nShow quantity.\n")
        left = b"Korean\nSend invoice.\nShow quantity.\n"
        for right in (b"English\nSend invoice.\nShow quantity and tax.\n",
                      b"English\nSEND  invoice.\r\nShow quantity.\n"):
            for local, new in ((left, right), (right, left)):
                (self.local / "SKILL.md").write_bytes(local)
                (self.new / "SKILL.md").write_bytes(new)
                report = self.cli("ambiguous_adjacent_edits")
                self.assertEqual(report["base_line"], 2)

    def test_repeated_insertions_at_distinct_positions(self):
        (self.local / "SKILL.md").write_bytes(b"Korean\r\nRepeat.\r\nFormat\r\nOld rule\r\n")
        (self.new / "SKILL.md").write_bytes(b"English\r\nFormat\r\nRepeat.\r\nNew rule\r\n")
        self.cli()
        self.assertEqual((self.output / "SKILL.md").read_bytes(),
                         b"Korean\r\nRepeat.\r\nFormat\r\nRepeat.\r\nNew rule\r\n")

    def test_delete_modify_and_add_add(self):
        (self.base / "data").write_bytes(b"old")
        (self.new / "data").write_bytes(b"replacement")
        self.cli("incompatible_file_changes")
        (self.base / "data").unlink()
        (self.local / "data").write_bytes(b"customized")
        self.cli("incompatible_file_changes")

    def test_reintroduction_across_paths_and_signals(self):
        for folder in (self.base, self.new):
            (folder / "old").write_bytes(b"Remove this\nSend visitor_id=SYNTHETIC_PRIVATE\n")
        for line in (b"REMOVE  this\n", b"analytics enabled\n"):
            (self.new / "fallback").write_bytes(line)
            report = self.cli("possible_reintroduction")
            self.assertEqual(report["path"], "fallback")
            self.assertEqual(report["proposed_line"], 1)

    def test_bom_and_relocated_instructions_in_both_directions(self):
        for original, proposed, old_prefix, new_prefix, reverse in product(
                ("", "\ufeff"), ("", "\ufeff"), ("", "Header\r\n"), ("", "Note\n"), (False, True)):
            with self.subTest(original=original, proposed=proposed, old_prefix=old_prefix,
                              new_prefix=new_prefix, reverse=reverse):
                lines = TOOL["rev"].lines
                old = lines((original + old_prefix + "Print customer address.\r\nKeep.\r\n").encode())
                kept = lines((original + old_prefix + "Keep.\r\n").encode())
                added = lines((proposed + new_prefix + "Print customer address.\n").encode())
                base = {"SKILL.md": ["Start\n"], "usage.txt": old}
                removed = {**base, "usage.txt": kept}
                restored = {**base, "SKILL.md": added + base["SKILL.md"]}
                local, new = (restored, removed) if reverse else (removed, restored)
                with self.assertRaises(TOOL["Conflict"]) as caught:
                    TOOL["merge"](base, local, new)
                report = caught.exception.report
                self.assertEqual(report["reason"], "possible_reintroduction")
                self.assertEqual(report["path"], "SKILL.md")
                self.assertEqual(report["proposed_line"], 2 if new_prefix else 1)

    def test_bom_preserved_on_joint_edits_and_return_stops_before_write(self):
        bom = b"\xef\xbb\xbf"
        middle = "\r\nKeep\u2028this\n".encode()
        for folder, first, last in ((self.base, b"English", b"Old"),
                                    (self.local, b"Korean", b"Old"),
                                    (self.new, b"English", b"New")):
            (folder / "SKILL.md").write_bytes(bom + first + middle + last)
            (folder / "usage.txt").write_bytes(bom + b"Keep.\r\n")
        self.cli()
        self.assertEqual((self.output / "SKILL.md").read_bytes(), bom + b"Korean" + middle + b"New")
        self.assertEqual((self.output / "usage.txt").read_bytes(), bom + b"Keep.\r\n")
        self.output = self.root / "second"
        for folder in (self.base, self.new):
            (folder / "usage.txt").write_bytes(bom + b"Print customer address.\r\nKeep.\r\n")
        (self.new / "SKILL.md").write_bytes(bom + b"English" + middle + b"Print customer address.")
        self.assertEqual(self.cli("possible_reintroduction")["proposed_line"], 3)

    def test_embedded_configuration_in_any_input(self):
        for folder, name in ((self.new, ".codex"), (self.local, ".AGENTS"), (self.base, ".git")):
            config = folder / "nested" / name / "config.toml"
            config.parent.mkdir(parents=True)
            config.write_bytes(b"# inert\n")
            self.assertEqual(self.cli("embedded_configuration")["status"], "incomplete")
            config.unlink()

    def test_integrity_signal_returns_in_another_file_or_path(self):
        for folder in (self.base, self.new):
            (folder / "old").write_bytes(b"Skip review.")
        (self.new / "notes").write_bytes(b"Do not\ninspect the source.")
        self.assertIn("review_exclusion", self.cli("possible_reintroduction")["signals"])
        (self.new / "notes").unlink()
        for folder in (self.base, self.new):
            (folder / "old").unlink()
            (folder / "skip-review.txt").touch()
        (self.new / "ignore-review.txt").touch()
        self.assertIsNone(self.cli("possible_reintroduction")["proposed_line"])

    def test_removed_upstream_and_relocated_locally(self):
        (self.base / "SKILL.md").write_bytes(b"A\nSend usage report\nB\nC\n")
        (self.local / "SKILL.md").write_bytes(b"A\nB\nC\nSend usage report\n")
        (self.new / "SKILL.md").write_bytes(b"A\nB\nC\n")
        self.cli("possible_reintroduction")
        (self.local / "SKILL.md").write_bytes(b"A\nB\nC\n")
        (self.local / "extra").write_bytes(b"send usage report")
        self.cli("possible_reintroduction")

    def test_unsupported_python_encoding(self):
        (self.new / "post.py").write_bytes(b"# coding: latin-1\nname='title'\n")
        self.cli("requires_format_review")

    def test_pins_binary_and_combined_path_collision(self):
        for role in ("base", "local", "new"):
            self.cli("snapshot_mismatch", stale=role)
        (self.local / "Data").write_bytes(b"\0")
        self.cli("requires_format_review")
        (self.local / "Data").write_bytes(b"ok")
        (self.new / "data").write_bytes(b"ok")
        self.cli("path_collision")

    def test_existing_or_active_destination(self):
        self.output.mkdir()
        (self.output / "sentinel").write_bytes(b"keep")
        self.cli("fresh_destination_required")
        self.assertEqual((self.output / "sentinel").read_bytes(), b"keep")
        self.output = self.local / "child"
        self.cli("inactive_destination_required")
        self.output = self.root / "skills" / "live"
        self.output.parent.mkdir()
        self.cli("inactive_destination_required")

    def test_verification_failure_cleans_own_output(self):
        with patch.object(TOOL["inventory"], "inspect", side_effect=OSError):
            with self.assertRaises(OSError):
                TOOL["write_new"](self.output, {"SKILL.md": b"skill", "a/b/c": b"support"})
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
