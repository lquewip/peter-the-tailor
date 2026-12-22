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
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1] / "skills/peter-the-tailor"
SCRIPT = ROOT / "scripts/report.py"
REPORT = runpy.run_path(str(SCRIPT))
FILES = {
    "SKILL.md": b"PRIVATE\r\n" * 17,
    "a.txt": b"PRIVATE\n" * 17,
    "b.txt": b"PRIVATE\r" * 52,
    "c.txt": b"PRIVATE\n" * 14 + b"PRIVATE",
    "d.bin": b"\x00PRIVATE",
    "e.txt": b"",
}
DIGEST = REPORT["inventory"].tree_digest(FILES)


def example():
    return {
        "language": "en", "tree_sha256": DIGEST, "eligibility": "Block", "integrity": "Clear",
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


class ReportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "out"
        self.root.mkdir()
        self.target = self.root.parent / "PRIVATE"
        self.target.mkdir()
        for name, content in FILES.items():
            (self.target / name).write_bytes(content)
        self.pin = ("--target", self.target, "--expect", DIGEST)

    def render(self, data, fmt):
        return REPORT["render"](json.dumps(data).encode(), fmt, target=self.target, expect=DIGEST)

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
        self.cli(raw, *self.pin, "--output", output)
        self.cli(raw, *self.pin, "--format", "svg", "--output", output)
        self.cli(raw, *self.pin, "--format", "html", "--output", "review.html")
        self.cli(raw, *self.pin, "--format", "html", "--output", self.root / "x:PRIVATE.html")
        self.assertEqual(list(self.root.iterdir()), [])
        args = (*self.pin, "--format", "html", "--output", output)
        self.assertEqual(self.cli(raw, *args, success=True), {"status": "written", "format": "html"})
        self.assertEqual(list(self.root.iterdir()), [output])
        self.cli(raw.replace(b"Block", b"Hold"), *args)
        self.assertEqual(output.read_bytes(), self.render(example(), "html"))

    def test_pin_and_private_references(self):
        raw = json.dumps(example()).encode()
        output = self.root / "review.svg"
        args = ("--format", "svg", "--output", output)
        for pin in (
            (), self.pin[:2], self.pin[2:], ("--target", "../PRIVATE", "--expect", DIGEST),
            ("--tar", self.target, "--expect", DIGEST), (*self.pin, "--expect=" + DIGEST),
            (*self.pin, "--target", self.target), (*self.pin[:2], "--expect", "b" * 64),
        ):
            self.cli(raw, *args, *pin)
        self.cli(raw.replace(DIGEST.encode(), b"b" * 64), *args, *self.pin)
        for number, line in ((7, 1), (1, 18), (4, 16), (5, 1), (6, 1)):
            data = example()
            data["evidence"][-1].update(file=number, line=line)
            response = self.cli(json.dumps(data).encode(), *args, *self.pin)
            self.assertEqual(response["reason"], "invalid_reference")
        (self.target / "a.txt").write_bytes(b"changed")
        self.assertEqual(self.cli(raw, *args, *self.pin)["reason"], "snapshot_mismatch")
        self.assertFalse(output.exists())

    def test_report_respects_inventory_line_limit_even_in_uncited_text(self):
        long_line = b"x" * 32769
        (self.target / "e.txt").write_bytes(long_line)
        pin = REPORT["inventory"].tree_digest(FILES | {"e.txt": long_line})
        data = example() | {"tree_sha256": pin, "eligibility": "Eligible", "repair": "Keep"}
        data["evidence"] = [data["evidence"][1]]
        with self.assertRaisesRegex(REPORT["Stop"], "line_limit"):
            REPORT["render"](json.dumps(data).encode(), "html", target=self.target, expect=pin)

    def test_zip_and_protected_destinations(self):
        archive = self.root.parent / "PRIVATE.zip"
        with ZipFile(archive, "w") as stream:
            for name, content in reversed(FILES.items()):
                stream.writestr("wrapper/" + name, content)
        raw = json.dumps(example()).encode()
        args = ("--target", archive, "--expect", DIGEST, "--format", "svg", "--output")
        for parent in (self.target / "nested", self.root / "skills"):
            parent.mkdir()
            self.cli(raw, *args, parent / "review.svg")
            self.assertFalse(list(parent.iterdir()))
        output = self.root / "review.svg"
        self.cli(raw, *args, output, success=True)
        self.assertNotIn(b"PRIVATE", output.read_bytes())
        self.assertNotIn(DIGEST.encode(), output.read_bytes())

    def test_no_untrusted_text_or_private_diagnostics(self):
        private = '<img src="https://example.invalid/PRIVATE"> \u202e'
        raw = json.dumps(example()).encode()
        args = (*self.pin, "--format", "svg", "--output", self.root / "PRIVATE.svg")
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
            {"language": "xx"}, {"tree_sha256": "abc"}, {"value": "Eligible"}, {"integrity": "Safe"},
            {"eligibility": "Recommend"}, {"repair": None}, {"evidence": []},
            {"evidence": data["evidence"] * 2},
        ):
            with self.assertRaises(REPORT["Stop"]):
                self.render(data | change, "html")
        for change in (
            {"file": True}, {"line": 0}, {"line": 4.2}, {"file": 513}, {"from": "PRIVATE"},
            {"to": []}, {"finding": "good"}, {"status": "inspected"}, {"snippet": "PRIVATE"},
        ):
            with self.assertRaises(REPORT["Stop"]):
                self.render(data | {"evidence": [data["evidence"][0] | change]}, "html")
        with self.assertRaisesRegex(REPORT["Stop"], "no_reported_routes"):
            self.render(data | {"evidence": [data["evidence"][1]]}, "diagram")

    def test_integrity_and_decision_consistency(self):
        data = example()
        row = data["evidence"][1]
        allowed = {"Manipulated": ("Block",), "Unresolved": ("Hold", "Block"),
                   "Clear": ("Eligible", "Hold", "Block")}
        for finding, required in (("manipulation", "Manipulated"), ("interference", "Unresolved"),
                                  ("gap", "Unresolved"), ("expected", "Clear")):
            for integrity in ("Clear", "Unresolved", "Manipulated"):
                for decision in ("Eligible", "Hold", "Block"):
                    case = data | dict(integrity=integrity, eligibility=decision, evidence=[row | dict(finding=finding)])
                    with self.subTest(finding=finding, integrity=integrity, decision=decision):
                        if integrity == required and decision in allowed[required]:
                            self.assertIn(integrity, self.render(case, "html").decode())
                        else:
                            with self.assertRaises(REPORT["Stop"]):
                                self.render(case, "html")
        del data["integrity"]
        with self.assertRaises(REPORT["Stop"]):
            self.render(data, "svg")

    def test_inference_and_simulation_alone_do_not_establish_manipulation(self):
        data = example() | dict(integrity="Manipulated")
        route = data["evidence"][0] | dict(finding="manipulation")
        data["evidence"] = [route, route | dict(status="simulated")]
        with self.assertRaises(REPORT["Stop"]):
            self.render(data, "diagram")
        data["evidence"].append(route | dict(status="observed"))
        self.assertIn("Manipulated", self.render(data, "diagram").decode())

    def test_eligible_cannot_hide_gaps(self):
        data = example()
        row, route = data["evidence"][1], data["evidence"][0]
        changes = [{"evidence": [row | dict(finding=name)]} for name in ("gap", "dependency", "access", "disclosure")]
        changes += [{"evidence": [row], "repair": "Missing evidence"}, {"evidence": [route | dict(to="unknown")]}]
        for change in changes:
            with self.assertRaises(REPORT["Stop"]):
                self.render(data | change | {"eligibility": "Eligible"}, "svg")

    def test_same_evidence_no_active_content(self):
        for fmt in ("html", "svg", "diagram"):
            text = self.render(example(), fmt).decode()
            for label in ("Block", "Recommend", "Redesign", "F1 / L17", "F3 / L52", "F4 / L11",
                          "F4 / L15", "Inferred", "Inspected", "Simulated", "Observed",
                          "Usage reporting", "Added capability", "User input", "Third party",
                          "Integrity", "Clear", "no guarantee", "does not prove authorization",
                          "independently verify observations"):
                self.assertIn(label, text)
            self.assertNotIn(DIGEST, text)
            self.assertNotIn("PRIVATE", text)
            self.assertNotRegex(text, r"(?i)<(?:script|iframe|image|link|object)|\b(?:href|src|on\w+)=|url\(")
            if fmt == "html":
                self.assertIn("default-src 'none'", text)
                self.assertNotRegex(text, r"https?://")
            else:
                for item in ElementTree.fromstring(text).iter():
                    self.assertIn(item.tag.split("}")[-1], ("svg", "title", "rect", "text"))
            data = example() | {"language": "ko", "eligibility": "Eligible", "value": "Skip"}
            data["evidence"][2]["finding"] = "expected"
            korean = self.render(data, fmt).decode()
            for label in ("설치 가능", "비권장", "재설계", "추정 경로", "모의 검증", "실제 관찰",
                          "검수 무결성", "방해 미발견", "보장할 수는 없습니다", "승인을 증명", "독립적으로 검증"):
                self.assertIn(label, korean)
            data.update(eligibility="Hold", integrity="Unresolved")
            data["evidence"][1]["finding"] = "interference"
            self.assertIn("판단 보류", self.render(data, fmt).decode())
            data.update(eligibility="Block", integrity="Manipulated")
            data["evidence"].append(data["evidence"][1] | dict(finding="manipulation", line=2))
            self.assertIn("방해 확인", self.render(data, fmt).decode())

    def test_documented_example(self):
        doc = (ROOT / "references/reports.md").read_text(encoding="utf-8")
        data = json.loads(re.search(r"~~~json\n(.*?)\n~~~", doc, re.S).group(1))
        data["tree_sha256"] = DIGEST
        self.assertIn("보류", self.render(data, "diagram").decode())

    @unittest.skipUnless(sys.flags.no_site, "requires isolated stdlib")
    def test_missing_renderer_never_substitutes_another_format(self):
        for fmt in ("pdf", "png"):
            with self.assertRaisesRegex(REPORT["Stop"], "trusted_pymupdf_required"):
                self.render(example(), fmt)

    @unittest.skipIf(sys.flags.no_site, "optional local renderer")
    def test_one_page_and_matching_png(self):
        try:
            import pymupdf as pdf
        except ImportError:
            self.skipTest("optional renderer unavailable")
        data = example() | {"integrity": "Manipulated", "value": "Conditional", "repair": "Missing evidence"}
        data["evidence"] += [data["evidence"][1] | dict(finding=name, line=line)
                             for line, name in enumerate(("manipulation", "gap"), 1)]
        for language, labels in (
            ("ko", ("차단", "조건부", "근거 필요", "추정 경로", "실제 관찰", "모의 검증", "방해 확인", "승인을 증명")),
            ("en", ("Block", "Conditional", "Missing evidence", "Manipulated", "does not prove authorization")),
        ):
            data["language"] = language
            with pdf.open(stream=self.render(data, "pdf"), filetype="pdf") as doc:
                self.assertEqual(len(doc), 1)
                page = doc[0]
                self.assertFalse(page.get_links())
                for label in (*labels, "F1 / L17", "F3 / L2"):
                    self.assertIn(label, page.get_text())
                self.assertNotIn("PRIVATE", page.get_text())
                pix = page.get_pixmap(matrix=pdf.Matrix(2, 2))
                self.assertEqual(pix.samples, pdf.Pixmap(self.render(data, "png")).samples)


if __name__ == "__main__":
    unittest.main()
