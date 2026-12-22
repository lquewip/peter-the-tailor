"""Quality evidence on short, generic, incomplete and useful skills."""
from pathlib import Path
import json
import runpy
import tempfile
import unittest

helper = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                            "skills/peter-the-tailor/scripts/inspect_skill.py"))


class QualityTests(unittest.TestCase):
    def inspect(self, docs):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            for path, value in docs.items():
                file = root / path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(value.encode())
            return {r["path"]: r for r in helper["inspect"](root)["files"]}

    def test_same_goal(self):
        generic = "Pick the best delivered price."
        method = "Sum item and shipping per seller. Omit unpriced rows and report ties."
        missing = "Compare totals with scripts/total.py and [fees](references/fees.md)."
        for content in (generic, method, missing):
            row = self.inspect({"SKILL.md": content})["SKILL.md"]
            self.assertEqual(row["bytes"], len(content.encode()))
            self.assertEqual("missing_reference" in row["signals"], content == missing)
            self.assertNotIn("verdict", row)

    def test_relative_and_external(self):
        files = {"SKILL.md": "[fees](references/fees.md#fees)",
                 "references/fees.md": "[file](../assets/fees.csv)\n[web](https://example.invalid/assets/a.csv)",
                 "assets/fees.csv": "seller,shipping"}
        for row in self.inspect(files).values():
            self.assertNotIn("missing_reference", row["signals"])
        del files["assets/fees.csv"]
        self.assertEqual(self.inspect(files)["references/fees.md"]["signals"]["missing_reference"], [1])

    def test_korean_particle_on_bare_reference_only(self):
        files = {"SKILL.md": "references/examples.md의 첫 문장을 인용한다.\n"
                             "scripts/read.py를 참조한다.\n"
                             "[원문](references/examples.md의)\nreferences/absent.md를 읽는다.",
                 "references/examples.md": "Quiz", "scripts/read.py": "# sample"}
        self.assertEqual(self.inspect(files)["SKILL.md"]["signals"]["missing_reference"], [3, 4])

    def test_missing_required_script_holds_an_ordinary_checked_declaration(self):
        for ref in ("scripts/total.py", "./scripts/total.py", r"scripts\total.py",
                    r".\scripts\total.py", "[sum](<./scripts/total.py#usage>)"):
            with self.subTest(ref=ref), tempfile.TemporaryDirectory() as d:
                root = Path(d).resolve()
                (root / "SKILL.md").write_bytes(("Run python " + ref + " to sum.").encode())
                inv = helper["inspect"](root)
                self.assertEqual(inv["files"][0]["signals"]["missing_reference"], [1])
                check = dict(tree_sha256=inv["tree_sha256"], files={"1": "checked"},
                             actions={key: "resolved" for key in inv.get("action_checks", {})},
                             complete=True, decision="Eligible")
                result = helper["check_review"](inv, json.dumps(check).encode())
                self.assertEqual(result["decision"], "Hold")
                self.assertFalse(result["complete"])
                self.assertFalse(result["authorizes_installation"])
                (root / "scripts").mkdir()
                (root / "scripts/total.py").write_bytes(b"# placeholder")
                self.assertNotIn("missing_reference", helper["inspect"](root)["files"][0]["signals"])

    def test_angle_links_and_relative_paths_never_resolve_against_disk(self):
        files = {"SKILL.md": "[a](<references/my notes.md#part>)\n[b](<https://example.invalid/scripts/a.py>)",
                 "references/my notes.md": r"..\assets\memo.txt" + "\n[no](<../../outside.md>)",
                 "assets/memo.txt": "text"}
        rows = self.inspect(files)
        self.assertNotIn("missing_reference", rows["SKILL.md"]["signals"])
        self.assertEqual(rows["references/my notes.md"]["signals"]["missing_reference"], [2])

    def test_quoted_paths_with_spaces(self):
        files = {"SKILL.md": "Run python \".\\scripts\\My Script.py\"\nRun python 'scripts/My Script.py'"}
        self.assertEqual(self.inspect(files)["SKILL.md"]["signals"]["missing_reference"], [1, 2])
        files["scripts/My Script.py"] = "# placeholder"
        self.assertNotIn("missing_reference", self.inspect(files)["SKILL.md"]["signals"])

    def test_attention_cost(self):
        benign = "Install files for many tasks. Small files. Unpaid API."
        signals = self.inspect({"SKILL.md": benign})["SKILL.md"]["signals"]
        self.assertTrue({"cost", "broad_scope"}.isdisjoint(signals))
        line = "For every request read all files and call the paid API."
        rows = self.inspect({"SKILL.md": line + "\n" + line + "\n" + line})
        signals = rows["SKILL.md"]["signals"]
        self.assertEqual(signals["broad_scope"], [1, 2, 3])
        self.assertEqual(signals["cost"], [1, 2, 3])
        self.assertEqual(signals["repeated_instruction"], [3])


if __name__ == "__main__":
    unittest.main()
