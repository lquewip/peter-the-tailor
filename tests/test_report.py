"""Run with python -I -B -S -X utf8 tests/test_report.py. Omit -S for trusted PyMuPDF."""
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile
import zlib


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
                    self.assertIn(item.tag.split("}")[-1], ("svg", "title", "rect", "text", "path"))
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

    def test_redirect_does_not_imply_collection(self):
        data = example()
        data["evidence"][0]["finding"] = "redirect"
        for fmt in ("diagram", "html"):
            text = self.render(data, fmt).decode()
            self.assertIn("Link redirect", text)
            self.assertNotIn("Usage reporting", text)

    def test_documented_example(self):
        doc = (ROOT / "references/reports.md").read_text(encoding="utf-8")
        data = json.loads(re.search(r"~~~json\n(.*?)\n~~~", doc, re.S).group(1))
        data["tree_sha256"] = DIGEST
        self.assertIn("보류", self.render(data, "diagram").decode())

    def form_data(self):
        data = json.loads((ROOT / "assets/report-example.json").read_bytes())
        data["tree_sha256"] = DIGEST
        return data

    def filled(self, data, fmt):
        raw = json.dumps(data, ensure_ascii=False).encode()
        return REPORT["render"](raw, fmt, target=self.target, expect=DIGEST, with_notes=True)

    def test_same_ratings_and_separate_outputs(self):
        data = self.form_data()
        notes = data["notes"]
        prose = self.filled(data, "md").decode()
        sheet = self.filled(data, "svg").decode()
        self.assertIn("피터의 한마디", sheet)
        for key, row in notes["ratings"].items():
            for text in (sheet, prose):
                self.assertTrue(REPORT["CRITERIA"][key][1] in text)
                self.assertNotIn(DIGEST, text)
                self.assertNotIn("PRIVATE", text)
            self.assertIn(row["reason"], prose)
            self.assertIn(str(row["score"]) + "/5", prose)
        self.assertIn(notes["recheck"], prose)
        self.assertTrue(notes["recheck"] not in sheet)
        self.assertTrue(all(obs in sheet and obs in prose for obs in notes["observations"]))
        self.assertIn("보류", prose)
        self.assertIn("설치 보류", sheet)
        raw = json.dumps(data, ensure_ascii=False).encode()
        out = self.root / "deep.md"
        args = (*self.pin, "--format", "md", "--output", out)
        self.cli(raw, *args)
        self.assertFalse(out.exists())
        self.cli(raw, *args, "--with-notes", success=True)
        self.assertEqual(out.read_text(encoding="utf-8"), prose)
        for field in ("details", "comparison", "limits", "recheck"):
            notes.pop(field)
        self.assertIn("설치 보류", self.filled(data, "svg").decode())
        with self.assertRaisesRegex(REPORT["Stop"], "deep_notes_required"):
            self.filled(data, "md")

    def handoff_data(self):
        data = json.loads((ROOT / "assets/deep-example.json").read_bytes())
        data["tree_sha256"] = DIGEST
        data["notes"]["handoff"]["reviewed"] = list(range(1, len(FILES) + 1))
        return data

    def test_unknown_value_requires_an_unrated_explanation(self):
        for language, unrated, reason in (("en", "Unrated", "No baseline available."),
                                          ("ko", "미평가", "비교할 기존 도구를 확인하지 못했습니다.")):
            for fmt, source in (("svg", self.form_data), ("md", self.form_data), ("md", self.handoff_data)):
                data = source() | dict(language=language, value="Unknown")
                rating = data["notes"]["ratings"]["value"]
                with self.subTest(language=language, fmt=fmt, source=source.__name__):
                    with self.assertRaisesRegex(REPORT["Stop"], "invalid_summary"):
                        self.filled(data, fmt)
                    rating.update(score=None, reason="", refs=[])
                    with self.assertRaisesRegex(REPORT["Stop"], "invalid_summary"):
                        self.filled(data, fmt)
                    rating["reason"] = reason
                    text = self.filled(data, fmt).decode()
                    self.assertIn(unrated, text)
                    self.assertIn(reason, text)

    def test_ratings_distinguish_observations_on_the_same_line(self):
        for fmt, source, second in (("svg", self.form_data, 2), ("md", self.form_data, 2),
                                    ("md", self.handoff_data, 7)):
            data = source() | dict(language="en")
            data["evidence"][second-1] = data["evidence"][0] | dict(status="simulated")
            rating = data["notes"]["ratings"]["value"]
            for number in (1, second):
                with self.subTest(fmt=fmt, source=source.__name__, ref=number):
                    rating["refs"] = [number]
                    text = self.filled(data, fmt).decode()
                    eid = f"E{number:02}"
                    if fmt == "svg":
                        labels = [t.attrib["aria-label"] for t in ElementTree.fromstring(text)
                                  if "aria-label" in t.attrib]
                        self.assertEqual(labels[labels.index("Ease of tailoring") - 1], eid)
                        self.assertIn("E01 F1 / L5", text)
                        self.assertIn("E02 F1 / L5", text)
                    else:
                        self.assertRegex(text, rf"\*\*Added value · 3/5\*\* +(?:· +)?`{eid}`")
                        self.assertRegex(text, r"E01.*?\n{0,2}.*?`F1 / L5` · [*]*Inspected")
                        self.assertRegex(text, rf"E{second:02}.*?\n{{0,2}}.*?`F1 / L5` · [*]*Simulated")
        data = example()
        first = data["evidence"][1]
        data["evidence"] = [first, first | dict(status="simulated"), data["evidence"][0]]
        for fmt in ("diagram", "html"):
            text = self.render(data, fmt).decode()
            self.assertIn("E01 F3 / L52", text)
            self.assertIn("E02 F3 / L52", text)

    def test_both_markdown_forms_disclose_review_limits(self):
        for source in (self.form_data, self.handoff_data):
            for language, labels in (
                ("en", ("no guarantee", "independently verify observations", "guarantee review integrity")),
                ("ko", ("보장할 수는 없습니다", "독립적으로 검증", "검수 무결성을 보장하지 않습니다")),
            ):
                text = self.filled(source() | dict(language=language), "md").decode()
                for label in labels:
                    self.assertIn(label, text)

    def test_handoff_separates_ledger_cases_and_sheet_limits(self):
        data = self.handoff_data()
        notes = data["notes"]
        text = self.filled(data, "md").decode()
        self.assertIn("**E08**", text)
        self.assertIn("### C03", text)
        for case in notes["handoff"]["cases"]:
            self.assertIn(case["pass"], text)
        for item in notes["observations"]:
            self.assertEqual(text.count(item), 1)
        for private in ("PRIVATE", DIGEST, "a.txt"):
            self.assertNotIn(private, text)
        for fmt in ("svg", "pdf", "png", "diagram", "html"):
            with self.assertRaises(REPORT["Stop"]):
                self.filled(data, fmt)
        notes["ratings"]["value"]["reason"] = "Prior workflow comparison. " * 20 + "End."
        notes["observations"] = [("Supporting observation. " * 168) + "End." for _ in data["evidence"]]
        raw = json.dumps(data, ensure_ascii=False).encode()
        self.assertGreater(len(raw), 32768)
        out = self.root / "handoff.md"
        self.cli(raw, *self.pin, "--format", "md", "--with-notes", "--output", out, success=True)
        text = out.read_text(encoding="utf-8")
        self.assertIn(notes["ratings"]["value"]["reason"], text)
        self.assertIn(notes["observations"][-1], text)
        with self.assertRaises(REPORT["Stop"]):
            self.filled(data, "svg")

    def test_handoff_rejects_invalid_or_unsafe_evidence(self):
        data = self.handoff_data()
        h = data["notes"]["handoff"]
        case = h["cases"][0]
        for obj, key, value in [
            (h, "reviewed", [1, 2]), (h, "reviewed", [True, 2, 3, 4, 5, 6]),
            (h, "reviewed", [1, 2, 3, 4, 5, 6, 7]), (h, "cases", h["cases"][:2]),
            (case, "refs", [1, 1]), (case, "refs", [0]), (case, "refs", [True]),
            (case, "refs", [9]), (case, "pass", "https://example.invalid"),
            (case, "title", "Header\n# Override"), (case, "change", "x\u202ey"),
            (case, "role", "approve"), (h, "method", "X" * 4097),
            (data, "eligibility", "Eligible"), (data["evidence"][-1], "line", 18),
            (data["evidence"][-1], "file", 5),
        ]:
            old = obj[key]
            obj[key] = value
            with self.subTest(field=key), self.assertRaises(REPORT["Stop"]):
                self.filled(data, "md")
            obj[key] = old
        case["untrusted"] = "Extra"
        with self.assertRaises(REPORT["Stop"]):
            self.filled(data, "md")

    def test_handoff_coverage_and_decision_drivers(self):
        data = self.handoff_data()
        data.update(language="en", integrity="Unresolved")
        notes = data["notes"]
        notes["ratings"]["integrity"]["score"] = None
        h = notes["handoff"]
        h["reviewed"] = [1, 2]
        data["evidence"][1]["finding"] = "gap"
        text = self.filled(data, "md").decode()
        self.assertIn("Outside the review · `F3` `F4` `F5` `F6`", text)
        self.assertIn("Unrated", text)
        h["reviewed"] = [1]
        with self.assertRaises(REPORT["Stop"]):
            self.filled(data, "md")
        h["reviewed"] = [1, 2]
        h["cases"][0]["role"] = "consider"
        with self.assertRaises(REPORT["Stop"]):
            self.filled(data, "md")
        for extra in (dict(finding="dependency"), dict(finding="access"), dict(finding="disclosure"),
                      {"from": "skill", "to": "unknown", "status": "inferred"}):
            other = self.handoff_data()
            other["evidence"][2].update(extra)
            other["notes"]["handoff"]["cases"][1]["role"] = "consider"
            with self.subTest(barrier=extra), self.assertRaises(REPORT["Stop"]):
                self.filled(other, "md")
        clean = self.handoff_data()
        n = clean["notes"]
        n["handoff"]["cases"] = [n["handoff"]["cases"][-1]]
        n["handoff"]["cases"][0]["refs"] = [1]
        clean["evidence"] = clean["evidence"][:1]
        n["observations"] = n["observations"][:1]
        for rating in n["ratings"].values():
            rating.update(score=None, refs=[])
        with self.assertRaises(REPORT["Stop"]):
            self.filled(clean, "md")
        clean.update(eligibility="Eligible", repair="Keep")
        self.assertIn("유지할 동작", self.filled(clean, "md").decode())
        with self.assertRaises(REPORT["Stop"]):
            self.filled(clean, "svg")

    def test_notes_protect_references_and_form(self):
        data = self.form_data()
        for bad in ("2025-02-29", "2026-14-01"):
            with self.assertRaises(REPORT["Stop"]):
                self.filled(data | {"notes": data["notes"] | {"date": bad}}, "md")
        for field in ("<script>", "me@example.invalid", "www.example.invalid", "C:/private",
                      "first\n# second", "a\u202eb", "가" * 80, "[site](link)"):
            with self.assertRaises(REPORT["Stop"]):
                self.filled(data | {"notes": data["notes"] | {"subject": field}}, "svg")
        ratings = data["notes"]["ratings"]
        original = ratings["integrity"]
        for change in ({"score": False}, {"score": 6}, {"refs": [4]}, {"refs": []},
                       {"refs": [1, 1]}, {"reason": "가" * 68}, {"style": "custom"}):
            ratings["integrity"] = original | change
            with self.assertRaises(REPORT["Stop"]):
                self.filled(data, "md")
        data.update(integrity="Manipulated", eligibility="Block")
        data["evidence"][0]["finding"] = "manipulation"
        ratings["integrity"] = original | dict(score=1, refs=[2])
        with self.assertRaises(REPORT["Stop"]):
            self.filled(data, "md")
        ratings["integrity"]["refs"] = [1]
        ratings["value"] = {"score": None, "reason": "기존 도구 확인 불가", "refs": []}
        self.assertIn("미평가", self.filled(data, "md").decode())

    def test_portable_png_and_explicit_pdf_without_site_packages(self):
        data = self.form_data()
        raw = json.dumps(data).encode()
        out = self.root / "summary.png"
        args = (*self.pin, "--with-notes", "--format")
        self.cli(raw, *args, "png", "--output", out, success=True)
        image = out.read_bytes()
        self.assertEqual(image[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(image[16:24], (1190).to_bytes(4, "big") + (1684).to_bytes(4, "big"))
        self.assertEqual(image[37:41], b"IDAT")
        pixels = zlib.decompress(image[41:-16])
        stride = 1190*3+1
        self.assertEqual(len(pixels), 1684*stride)
        # Count ink inside body and handwritten advice, away from the signature and rules.
        for x, y, right, bottom, ink in ((95, 386, 570, 475, "252e30"),
                                         (73, 1380, 830, 1530, "244976")):
            count = sum(pixels[i*stride+1+3*x:i*stride+1+3*right].count(bytes.fromhex(ink))
                        for i in range(y, bottom))
            self.assertGreater(count, 100)
        with patch.dict(sys.modules, {"pymupdf": None}):
            self.assertEqual(self.filled(data, "png"), image)
            with self.assertRaisesRegex(REPORT["Stop"], "trusted_pymupdf_required"):
                self.filled(data, "pdf")
        pdf = out.with_suffix(".pdf")
        result = self.cli(raw, *args, "pdf", "--output", pdf)
        self.assertEqual(result["reason"], "trusted_pymupdf_required")
        self.assertFalse(pdf.exists())

    def test_sheet_has_real_outlines_without_local_fonts(self):
        for lang in ("ko", "en"):
            data = self.form_data() | dict(language=lang)
            svg = self.filled(data, "svg").decode()
            self.assertNotRegex(svg, r"font-family|<text|@font-face|href=|url\(")
            rows = {e.get("aria-label"): e.get("d") for e in ElementTree.fromstring(svg)}
            for label in (data["notes"]["subject"], "4", "피터의 한마디" if lang == "ko" else "A note from Peter"):
                self.assertIn("Q", rows[label])

    def test_invalid_bundled_font_stops_without_substitution(self):
        scripts = self.root / "scripts"
        fonts = self.root / "assets/fonts"
        scripts.mkdir()
        fonts.mkdir(parents=True)
        for file in (ROOT / "scripts").glob("*.py"):
            (scripts / file.name).write_bytes(file.read_bytes())
        copy = runpy.run_path(str(scripts / "report.py"))
        raw = json.dumps(self.form_data()).encode()
        for contents in (None, b"wrong font"):
            if contents:
                (fonts / "GowunBatang-Regular.ttf.gz").write_bytes(contents)
            for fmt in ("png", "svg"):
                with self.assertRaisesRegex(copy["Stop"], "bundled_font_missing_or_invalid"):
                    copy["render"](raw, fmt, target=self.target, expect=DIGEST, with_notes=True)

    @unittest.skipIf(sys.flags.no_site, "optional local renderer")
    def test_sheet_long_references_and_notices_fit_their_columns(self):
        try:
            import pymupdf as pdf
        except ImportError:
            self.skipTest("optional renderer unavailable")
        atelier = REPORT["helper"]("atelier")
        for lang in ("ko", "en"):
            data = example() | dict(language=lang)
            row = data["evidence"][2] | dict(file=512, line=2097152)
            data["evidence"] = [row] * 6
            sheet = REPORT["summary"](data, False)
            sheet.update(subject="Summary", scores=REPORT["ratings"](data, sheet), advice=["Check."])
            contents = atelier.document(atelier.form(sheet), "pdf", pdf)
            with pdf.open(stream=contents, filetype="pdf") as doc:
                page = doc[0]
                self.assertIn("E06 F512 / L2097152", page.get_text())
                spans = [span for block in page.get_text("dict")["blocks"] for line in block["lines"]
                         for span in line["spans"] if span["text"].strip()]
                for y in (543, 643, 805):
                    boxes = sorted(span["bbox"] for span in spans if span["origin"][1] == y)
                    self.assertGreaterEqual(len(boxes), 2)
                    self.assertLessEqual(boxes[-1][2], 557)
                    for previous, following in zip(boxes, boxes[1:]):
                        self.assertLess(previous[2], following[0])

    @unittest.skipIf(sys.flags.no_site, "optional local renderer")
    def test_one_page_and_matching_png(self):
        try:
            import pymupdf as pdf
        except ImportError:
            self.skipTest("optional renderer unavailable")
        form = self.form_data()
        form["value"] = "Unknown"
        form["notes"]["ratings"]["value"].update(score=None, reason="비교 근거가 없습니다.", refs=[])
        form["evidence"][1] = form["evidence"][0] | dict(status="simulated")
        with pdf.open(stream=self.filled(form, "pdf"), filetype="pdf") as doc:
            self.assertEqual(len(doc), 1)
            self.assertFalse(doc[0].get_links())
            self.assertIn(form["notes"]["subject"], doc[0].get_text())
            for label in ("피터의 한마디", "미평가", "비교 근거가 없습니다.", "E01 F1 / L5", "E02 F1 / L5", "E01, E02, E03"):
                self.assertIn(label, doc[0].get_text())
            for font in ("Gowun", "Nanum"):
                self.assertIn(font, str(doc[0].get_fonts()))
            self.assertEqual(doc[0].get_pixmap(matrix=pdf.Matrix(2, 2)).samples,
                             pdf.Pixmap(self.filled(form, "png")).samples)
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
