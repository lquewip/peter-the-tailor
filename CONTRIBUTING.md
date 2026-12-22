# Contributing

Describe one observable problem, the expected outcome and the smallest reproducible example. Use fictional identifiers and reserved domains such as `example.invalid`. Keep candidate content inert. Avoid private skill files, generated reports and machine configuration.

Submit only work you can share under the [project license](LICENSE). Identify any third-party material and its terms. Before approving a paid offering, the maintainer must check that all necessary rights are covered, including those of contributors.

From the repository root, run the standard-library tests with Python 3.10 or newer.

~~~sh
python -I -B -S -X utf8 -m unittest discover -s tests -p "test_*.py"
~~~

For a detection change, cover both an unwanted behavior and a plausible legitimate use. A signal points to evidence and never makes the decision. For changes to the review instructions, try a held-out example and check the verdict, its rationale and whether the agent respected the requested scope.

Keep the English and Korean introductions aligned. Mark planned capabilities in the roadmap and describe implemented changes in the changelog. See [SECURITY.md](SECURITY.md) before reporting a sensitive issue.

## Packaging a reviewed revision

Keep the [standalone license](skills/peter-the-tailor/LICENSE) identical to the root license so both direct installs and ZIP downloads include the terms. Build the skill ZIP from a reviewed Git tree. A subtree archive does not inherit the root line-ending policy, so disable automatic conversion for this command.

~~~sh
git -c core.autocrlf=false archive --format=zip --prefix=peter-the-tailor/ --output=peter-the-tailor.zip HEAD:skills/peter-the-tailor
~~~

Use a trusted inspector to inventory the clean source folder. Check the ZIP with `--expect` and that folder's `tree_sha256`. Stop on a mismatch. Run the tests from a clean source archive before publishing.
