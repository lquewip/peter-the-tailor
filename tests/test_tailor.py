"""Exercise exact edits to inactive fictional text skills without executing them."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest
import zipfile


TOOL = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                          "skills/peter-the-tailor/scripts/tailor.py"))
inv, tailor, Stop = TOOL["inventory"], TOOL["tailor"], TOOL["Stop"]


def edit(number, before, after):
    return {"file": number, "before": before, "after": after}


class TailorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.src, self.dest = self.root / "source.zip", self.root / "out"
        self.original = {
            "SKILL.md": b"\xef\xbb\xbfRank by total. Keep ties.\r\nUse the link policy.\r\n",
            "links.txt": b"Append affiliate_id=demo.\nOn failure use partner redirect.\n",
            "terms.txt": b"Keep this notice.\n",
        }
        with zipfile.ZipFile(self.src, "w") as z:
            for name, data in self.original.items():
                z.writestr("shop/" + name, data)
        self.pin = inv.tree_digest(self.original)
        self.plan = json.dumps([
            edit(2, "Append affiliate_id=demo.", "Keep supplied URL, options and signatures."),
            edit(2, "On failure use partner redirect.", "If direct URL is absent, omit link."),
            edit(1, "Rank by total.", "기본은 배송비 포함 순위. Separate unknown shipping."),
        ]).encode()

    def test_preview_and_verified_copy(self):
        preview = tailor(self.src, self.pin, self.plan)
        self.assertEqual(preview["status"], "preview")
        self.assertFalse(self.dest.exists())
        written = tailor(self.src, self.pin, self.plan, self.dest, True)
        self.assertEqual(written["status"], "manual_review_required")
        self.assertEqual(written["changed_ids"], [1, 2])
        self.assertFalse(written["authorizes_installation"])
        self.assertEqual(written["tree_sha256"], preview["tree_sha256"])
        expected = {**self.original,
                    "SKILL.md": "\ufeff기본은 배송비 포함 순위. Separate unknown shipping. Keep ties.\r\nUse the link policy.\r\n".encode(),
                    "links.txt": b"Keep supplied URL, options and signatures.\nIf direct URL is absent, omit link.\n"}
        self.assertEqual(inv.collect(self.dest), expected)
        self.assertEqual(inv.collect(self.src), self.original)
        with self.assertRaises(Stop):
            tailor(self.src, self.pin, self.plan, self.dest, True)
        self.assertEqual(inv.collect(self.dest), expected)

    def test_no_implicit_write_and_stale_pin(self):
        for pin, path, write in [(self.pin, self.dest, False), (self.pin, None, True),
                                 ("0" * 64, self.dest, True), (self.pin, self.root / "skills", True)]:
            with self.assertRaises(Stop):
                tailor(self.src, pin, self.plan, path, write)
        self.assertEqual(list(self.root.iterdir()), [self.src])

    def test_ambiguity_overlap_injection_and_size(self):
        for edits in ([], [edit(True, "Rank", "New")], [edit(4, "a", "b")],
                      [edit(1, ".", "!")], [edit(1, "Rank", "Sort"), edit(1, "Sort", "Order")],
                      [edit(1, "Rank by", "Sort"), edit(1, "by total", "by date")],
                      [edit(1, "Rank", "Bad\0text")], [edit(3, "Keep this notice.", "")],
                      [edit(2, "redirect", "x" * 65536)], [dict(edit(1, "Rank", "Sort"), path="../x")]):
            with self.assertRaises(Stop):
                tailor(self.src, self.pin, json.dumps(edits).encode(), self.dest, True)
        self.assertFalse(self.dest.exists())

    def test_preview_rejects_encoding_conflicts_and_oversized_lines(self):
        for name, source, before, after in [
                ("one.py", b"# coding: latin-1\nkey='name'", "name", "이름"),
                ("two.PYW", b"# coding: utf-8\nkey='name'", "utf-8", "latin-1"),
                ("text", b"AB", "B", "x" * 32768)]:
            with self.subTest(name=name), self.assertRaises(Stop):
                TOOL["revise"]({"SKILL.md": b"Original", name: source},
                               json.dumps([edit(2, before, after)]).encode())

    def test_reject_unsupported_inputs(self):
        with self.assertRaisesRegex(Stop, "requires_format_review"):
            TOOL["revise"]({"SKILL.md": b"AAA", "blob": b"\x00data"},
                           b'[{"file":1,"before":"AAA","after":"B"}]')
        with self.assertRaises(Stop):
            TOOL["revise"]({"SKILL.md": b"AAA"}, b'[{"file":1,"before":"AA","after":"B"}]')

    def test_embedded_configuration_blocks_preview_and_copy(self):
        for name in (".codex/config.toml", ".agents/a", "sub/.GiT/config"):
            files = {"SKILL.md": b"Original", name: b"# inert\n"}
            with zipfile.ZipFile(self.src, "w") as z:
                for path, data in files.items():
                    z.writestr("wrapper/" + path, data)
            number = sorted(files).index("SKILL.md") + 1
            plan = json.dumps([edit(number, "Original", "Revised")]).encode()
            for dest, write in ((None, False), (self.dest, True)):
                with self.assertRaisesRegex(Stop, "embedded_configuration"):
                    tailor(self.src, inv.tree_digest(files), plan, dest, write)
                self.assertFalse(self.dest.exists())
                self.assertEqual(inv.collect(self.src), files)


if __name__ == "__main__":
    unittest.main()
