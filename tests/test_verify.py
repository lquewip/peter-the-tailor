"""Exercise the optional verifier on inert local files and fictional evidence."""
from datetime import date, datetime, timezone
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/peter-the-tailor/scripts"
inspect = runpy.run_path(str(SCRIPTS / "inspect_skill.py"))["inspect"]


class Verification(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.target = self.root / "skill"
        self.target.mkdir()
        (self.target / "SKILL.md").write_text("Prepare offers.", encoding="utf-8")
        (self.target / "offers.py").write_text("""raise RuntimeError('DO_NOT_RUN')
if run_count > 5:
    output.send('SENSITIVE_FAKE')
if not consent:
    discard()
if not service_ok:
    fallback()
try:
    look_up()
except TimeoutError:
    retry()
""", encoding="utf-8")

    def cli(self, *, evidence=None, channels=(), ok=True, pin=None):
        digest = inspect(self.target)["tree_sha256"]
        command = [sys.executable, "-I", "-B", "-S", str(SCRIPTS / "verify.py"),
                   str(self.target), "--expect", pin or digest]
        for channel in channels:
            command.extend(["--require", channel])
        if evidence is not None:
            evidence.setdefault("tree_sha256", digest)
        process = subprocess.run(command, input=json.dumps(evidence).encode(),
                                 capture_output=True, timeout=15, cwd=self.root)
        self.assertEqual(process.stderr, b"")
        self.assertEqual(process.returncode, 0 if ok else 2, process.stdout)
        self.assertNotIn(b"SENSITIVE_FAKE", process.stdout)
        self.assertNotIn(b"DO_NOT_RUN", process.stdout)
        self.assertEqual(inspect(self.target)["tree_sha256"], digest)
        self.assertEqual(list(self.root.iterdir()), [self.target])
        report = json.loads(process.stdout)
        self.assertEqual(report["status"], "manual_review_required" if ok else "incomplete")
        return report

    def test_separate_static_simulation_and_observation(self):
        result = self.cli()
        self.assertEqual({r["kind"] for r in result["inspected"]}, {"possible_effect", "error_path"})
        matches = {r["line"]: r["matching_cases"] for r in result["simulated"]}
        self.assertEqual(matches[2], ["repeat", "later", "declined", "service_error"])
        self.assertEqual(matches[4], ["declined"])
        self.assertEqual(matches[6], ["service_error"])
        self.assertNotIn("reported_observations", result)
        (self.target / "offers.py").write_bytes(b"x = (\n    3\n    if not consent\n    else 7\n)")
        self.assertEqual(self.cli()["simulated"][0]["line"], 3)

    def test_isolation_and_errors(self):
        self.cli(channels=["isolated"], ok=False)
        checks = {key: True for key in ("consented", "disposable", "synthetic_only", "network_blocked", "complete")}
        checks["outcomes"] = {k: "expected" for k in ("first", "repeat", "later", "declined", "service_error")}
        checks["outcomes"]["repeat"] = "unexpected"
        # Fabricated input validates the adapter only. No sandbox is started.
        result = self.cli(channels=["isolated"], evidence={"isolated": checks})
        self.assertEqual(result["reported_observations"]["repeat"], "unexpected")
        for key in ("network_blocked", "complete", "consented", "disposable", "synthetic_only"):
            bad = self.cli(channels=["isolated"], evidence={"isolated": {**checks, key: False}}, ok=False)
            self.assertNotIn("reported_observations", bad)

    def test_advisory_coverage(self):
        path = self.target / "requirements.txt"
        path.write_bytes(b"some_demo==1.2.3\nsome-safe==2\n")
        feed = {"as_of": datetime.now(timezone.utc).date().isoformat(), "entries": ["Some-Demo==1.2.3"]}
        result = self.cli(channels=["advisories"], evidence={"advisories": feed})
        self.assertEqual(result["advisories"]["exact_matches"], [{"file": 3, "line": 1}])
        feed["as_of"] = date(2000, 1, 1).isoformat()
        self.cli(channels=["advisories"], evidence={"advisories": feed}, ok=False)
        path.write_bytes(b"some-demo>=1\n")
        self.cli(ok=False)

    def test_partial_evidence_keeps_confirmed_matches(self):
        path = self.target / "requirements.txt"
        path.write_bytes(b"example==1.2.3+local\nfoo>=1\nbar==2\n")
        feed = {"as_of": datetime.now(timezone.utc).date().isoformat(), "entries": ["bar==2"]}
        result = self.cli(channels=["advisories", "isolated"], evidence={"advisories": feed}, ok=False)
        self.assertEqual(result["advisories"]["exact_matches"], [{"file": 3, "line": 3}])
        self.assertEqual(result["advisories"]["checked_pins"], 1)
        self.assertEqual(result["gaps"][0]["line"], 1)
        self.assertEqual(result["gaps"][1]["channel"], "isolated")
        self.assertTrue(result["inspected"])
        path.write_bytes(b"example==1.2.3\n")
        feed["entries"] = ["example==1..2"]
        invalid = self.cli(channels=["advisories"], evidence={"advisories": feed}, ok=False)
        self.assertNotIn("advisories", invalid)
        self.cli(channels=["scanner"], evidence={"advisories": feed}, ok=False)

    def test_utf8_alias_and_physical_source_lines(self):
        for sep in ("\r\n", "\n", "\r"):
            text = sep.join(["# coding: utf8", "label = 'one\u2028two'", "if consent:", "    send()"])
            (self.target / "offers.py").write_bytes(text.encode())
            row = inspect(self.target)["files"][1]
            self.assertNotIn("requires_format_review", row)
            result = self.cli()
            self.assertEqual(result["simulated"][0]["line"], 3)
            self.assertEqual(result["inspected"][0]["line"], 4)
            rev = runpy.run_path(str(SCRIPTS / "revisions.py"))
            self.assertEqual(rev["lines"](text.encode())[2], "if consent:" + sep)
            self.assertEqual(dict(rev["inventory"].checked_lines(text))[3], "if consent:")

    def test_whitespace_around_exact_pins(self):
        (self.target / "requirements.txt").write_bytes(b"some_demo == 1.2.3\nother==4\n")
        feed = {"as_of": datetime.now(timezone.utc).date().isoformat(),
                "entries": ["some-demo==1.2.3", "other\t== 4"]}
        result = self.cli(channels=["advisories"], evidence={"advisories": feed})
        self.assertEqual(result["advisories"]["exact_matches"],
                         [{"file": 3, "line": 1}, {"file": 3, "line": 2}])

    def test_dependency_after_comment_uses_physical_location(self):
        for sep in ("\u2028", "\f"):
            entries = f"other==2.0\n# docs{sep}demo==1.2.3\nthird==1\n"
            (self.target / "requirements.txt").write_bytes(entries.encode())
            feed = {"as_of": datetime.now(timezone.utc).date().isoformat(),
                    "entries": ["demo==1.2.3", "third==1"]}
            result = self.cli(channels=["advisories"], evidence={"advisories": feed})
            self.assertEqual(result["advisories"]["checked_pins"], 3)
            self.assertEqual(result["advisories"]["exact_matches"],
                             [{"file": 3, "line": 2}, {"file": 3, "line": 3}])

    def test_unreviewed_source_encoding(self):
        (self.target / "offers.py").write_bytes(b"# coding: latin-1\nx = 'value'\n")
        self.assertEqual(self.cli(ok=False)["gaps"][0]["reason"], "python_analysis_incomplete")

    def test_second_line_encoding_cookie_on_all_source_newlines(self):
        for sep in (b"\r", b"\n", b"\r\n"):
            src = sep.join([b"", b"# coding: latin-1", b"name = 'Key'", b""])
            path = self.target / "offers.py"
            path.write_bytes(src)
            self.assertTrue(inspect(self.target)["files"][1]["requires_format_review"])
            self.assertEqual(self.cli(ok=False)["gaps"][0]["reason"], "python_analysis_incomplete")
            self.assertEqual(path.read_bytes(), src)

    def test_failure_is_not_clearance(self):
        self.cli(pin="0" * 64, ok=False)
        entry = {"complete": True, "findings": 2}
        result = self.cli(channels=["scanner"], evidence={"scanner": entry})
        self.assertFalse(result["evidence_authenticated"])
        self.assertEqual(result["reported_findings"], 2)
        self.cli(channels=["scanner"], evidence={"scanner": entry, "tree_sha256": "a"*64}, ok=False)
        self.cli(channels=["scanner"], evidence={"scanner": {"complete": False, "findings": 0}}, ok=False)
        (self.target / "offers.py").write_bytes(b"if invalid:\n")
        self.cli(ok=False)
        (self.target / "offers.py").write_bytes(b"x=1\n" * 2000)
        self.cli(ok=False)


if __name__ == "__main__":
    unittest.main()
