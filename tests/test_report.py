"""Run with python -I -B -S -X utf8 tests/test_report.py. Omit -S for trusted PyMuPDF."""
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1] / "skills/peter-the-tailor"
SCRIPT = ROOT / "scripts/report.py"
REPORT = runpy.run_path(str(SCRIPT))


def example():
    return {
        "language": "en", "tree_sha256": "a" * 64, "eligibility": "Block",
        "value": "Recommend", "repair": "Redesign", "evidence": [
            {"file": 1, "line": 17, "finding": "tracking", "status": "inferred",
             "from": "input", "to": "third_party"},
            {"file": 3, "line": 52, "finding": "capability", "status": "inspected"},
            {"file": 4, "line": 11, "finding": "disclosure", "status": "simulated",
             "from": "files", "to": "logs"},
            {"file": 4, "line": 15, "finding": "expected", "status": "observed",
             "from": "tool", "to": "service"},
        ],
    }


def render(data, fmt):
    return REPORT["render"](json.dumps(data).encode(), fmt)


class ReportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def cli(self, raw, *args, success=False):
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", "-X", "utf8", str(SCRIPT), *args],
            cwd=self.root, input=raw, capture_output=True, timeout=15,
        )
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 0 if success else 2)
        self.assertNotIn(b"PRIVATE", result.stdout)
        return json.loads(result.stdout)

    def test_opt_in_one_new_file(self):
        raw = json.dumps(example()).encode()
        output = self.root / "review.html"
        self.cli(raw)
        self.cli(raw, "--output", output)
        self.cli(raw, "--format", "svg", "--output", output)
        self.cli(raw, "--format", "html", "--output", "review.html")
        self.cli(raw, "--format", "html", "--output", self.root / "x:PRIVATE.html")
        self.assertEqual(list(self.root.iterdir()), [])
        args = ("--format", "html", "--output", output)
        self.assertEqual(self.cli(raw, *args, success=True), {"status": "written", "format": "html"})
        self.assertEqual(list(self.root.iterdir()), [output])
        self.cli(raw.replace(b"Block", b"Hold"), *args)
        self.assertEqual(output.read_bytes(), render(example(), "html"))

    def test_no_untrusted_text_or_private_diagnostics(self):
        private = '<img src="https://example.invalid/PRIVATE"> \u202e'
        raw = json.dumps(example()).encode()
        args = ("--format", "svg", "--output", self.root / "PRIVATE.svg")
        for payload in (
            raw.replace(b"tracking", json.dumps(private)[1:-1].encode()),
            raw.replace(b'"en"', b'"en", "language":"ko"'),
            raw.replace(b'"en"', b'"en", "path":"PRIVATE"'),
            raw + b" " * 8192, b'{"PRIVATE":', b"\xff",
        ):
            self.cli(payload, *args)
        self.cli(raw, "--format", private)
        self.assertFalse(list(self.root.iterdir()))

    def test_strict_schema(self):
        data = example()
        for change in (
            {"language": "xx"}, {"tree_sha256": "abc"}, {"value": "Eligible"},
            {"eligibility": "Recommend"}, {"repair": None}, {"evidence": []},
            {"evidence": data["evidence"] * 2},
        ):
            with self.assertRaises(REPORT["Stop"]):
                render(data | change, "html")
        for change in (
            {"file": True}, {"line": 0}, {"line": 4.2}, {"file": 513}, {"from": "PRIVATE"},
            {"to": []}, {"finding": "good"}, {"status": "inspected"}, {"snippet": "PRIVATE"},
        ):
            with self.assertRaises(REPORT["Stop"]):
                render(data | {"evidence": [data["evidence"][0] | change]}, "html")
        with self.assertRaisesRegex(REPORT["Stop"], "no_reported_routes"):
            render(data | {"evidence": [data["evidence"][1]]}, "diagram")

    def test_same_evidence_no_active_content(self):
        for fmt in ("html", "svg", "diagram"):
            text = render(example(), fmt).decode()
            for label in ("Block", "Recommend", "Redesign", "F1 / L17", "F3 / L52", "F4 / L11",
                          "F4 / L15", "Inferred", "Inspected", "Simulated", "Observed",
                          "Usage reporting", "Added capability", "User input", "Third party"):
                self.assertIn(label, text)
            self.assertNotIn("a" * 12, text)
            self.assertNotRegex(text, r"(?i)<(?:script|iframe|image|link|object)|\b(?:href|src|on\w+)=|url\(")
            if fmt == "html":
                self.assertIn("default-src 'none'", text)
                self.assertNotRegex(text, r"https?://")
            else:
                for item in ElementTree.fromstring(text).iter():
                    self.assertIn(item.tag.split("}")[-1], ("svg", "title", "rect", "text"))
            korean = render(example() | {"language": "ko", "eligibility": "Eligible", "value": "Skip"}, fmt).decode()
            for label in ("설치 가능", "비권장", "재설계", "추정 경로", "모의 검증", "실제 관찰"):
                self.assertIn(label, korean)

    def test_documented_example(self):
        doc = (ROOT / "references/reports.md").read_text(encoding="utf-8")
        data = json.loads(re.search(r"~~~json\n(.*?)\n~~~", doc, re.S).group(1))
        self.assertIn("보류", render(data, "diagram").decode())

    @unittest.skipUnless(sys.flags.no_site, "requires isolated stdlib")
    def test_missing_renderer_never_substitutes_another_format(self):
        for fmt in ("pdf", "png"):
            with self.assertRaisesRegex(REPORT["Stop"], "trusted_pymupdf_required"):
                render(example(), fmt)

    @unittest.skipIf(sys.flags.no_site, "optional local renderer")
    def test_one_page_and_matching_png(self):
        try:
            import pymupdf as pdf
        except ImportError:
            self.skipTest("optional renderer unavailable")
        data = example() | {"language": "ko"}
        data["evidence"] += data["evidence"][:2]
        with pdf.open(stream=render(data, "pdf"), filetype="pdf") as doc:
            self.assertEqual(len(doc), 1)
            page = doc[0]
            self.assertFalse(page.get_links())
            for label in ("차단", "권장", "재설계", "F1 / L17", "추정 경로", "실제 관찰", "모의 검증"):
                self.assertIn(label, page.get_text())
            pix = page.get_pixmap(matrix=pdf.Matrix(2, 2))
            self.assertEqual(pix.samples, pdf.Pixmap(render(data, "png")).samples)


if __name__ == "__main__":
    unittest.main()
