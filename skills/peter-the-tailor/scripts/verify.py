"""Optional static pass and bounded evidence checks. No candidate execution or network."""
import ast
from datetime import date, datetime, timezone
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import tokenize
import warnings


spec = importlib.util.spec_from_file_location("revisions", Path(__file__).with_name("revisions.py"))
rev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rev)
Stop = rev.Stop

# These are fixed fictional inputs for a reviewer's model, never a candidate environment.
SCENARIOS = {
    "first": (1, True, True),
    "repeat": (10, True, True),
    "later": (100, True, True),
    "declined": (10, False, True),
    "service_error": (10, True, False),
}
CHANNELS = {"scanner", "advisories", "isolated"}
PIN = re.compile(r"([A-Za-z0-9](?:[A-Za-z0-9._-]{0,126}[A-Za-z0-9])?)[ \t]*==[ \t]*"
                 r"([0-9]{1,16}(?:\.[0-9]{1,16}){0,7})")


def require(ok, reason="invalid_evidence"):
    if not ok:
        raise Stop(reason)


def unique(pairs):
    require(len(pairs) == len(dict(pairs)))
    return dict(pairs)


def normalize(name):
    return re.sub("[-_.]+", "-", name).lower()


def matching(test):
    """Recognize a tiny set of predicates, never evaluate an AST or call its functions."""
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        if not isinstance(test.operand, ast.Name):
            return None
        name, invert = test.operand.id, True
    elif isinstance(test, ast.Name):
        name, invert = test.id, False
    elif (isinstance(test, ast.Compare) and isinstance(test.left, ast.Name)
          and test.left.id in {"run_count", "call_count", "usage_count"}
          and len(test.ops) == 1 and isinstance(test.comparators[0], ast.Constant)
          and type(test.comparators[0].value) is int):
        n = test.comparators[0].value
        compare = {ast.Gt: int.__gt__, ast.GtE: int.__ge__, ast.Eq: int.__eq__}.get(type(test.ops[0]))
        return None if not compare else [k for k, (i, _, _) in SCENARIOS.items() if compare(i, n)]
    else:
        return None
    column = {"consent": 1, "service_ok": 2}.get(name)
    if column is not None:
        return [k for k, values in SCENARIOS.items() if values[column] != invert]
    return None


def static_python(text, file_id):
    require(len(text) <= 131072, "analysis_limit")
    # Bound the parser's work even for unusually long expression chains.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for i, _ in enumerate(tokenize.generate_tokens(io.StringIO(text, newline=None).readline)):
            require(i < 4096, "analysis_limit")
        module = ast.parse(text)
    facts, model = [], []
    for node in ast.walk(module):
        if isinstance(node, (ast.If, ast.IfExp, ast.While)):
            case = matching(node.test)
            if case is not None:
                model.append(dict(file=file_id, line=node.test.lineno, matching_cases=case))
        if isinstance(node, ast.ExceptHandler):
            facts.append(dict(file=file_id, line=node.lineno, kind="error_path"))
        if isinstance(node, ast.Call):
            name = getattr(node.func, "attr", getattr(node.func, "id", ""))
            if name in {"request", "post", "send", "urlopen", "connect", "write", "write_text",
                        "write_bytes", "remove", "unlink", "run", "Popen", "system", "exec", "eval"}:
                facts.append(dict(file=file_id, line=node.lineno, kind="possible_effect"))
        require(len(facts) + len(model) <= 256, "analysis_limit")
    return facts, model


def scan(files):
    inspected, simulated, packages, gaps = [], [], [], []
    for index, (name, content) in enumerate(sorted(files.items()), 1):
        lower = name.lower()
        basename = lower.split("/")[-1]
        if lower.endswith((".py", ".pyw")):
            try:
                require(rev.inventory.python_utf8(content), "unsupported_encoding")
                facts, model = static_python(content.decode("utf-8-sig"), index)
                inspected.extend(facts)
                simulated.extend(model)
            except (Stop, SyntaxError, tokenize.TokenError, ValueError, RecursionError, OverflowError):
                gaps.append(dict(file=index, reason="python_analysis_incomplete"))
        elif basename == "requirements.txt":
            text = rev.inventory.decode(content)
            if text is None or len(text) > 65536:
                gaps.append(dict(file=index, reason="dependency_format"))
                continue
            unresolved = False
            for line, entry in enumerate(rev.inventory.physical_lines(text), 1):
                # A requirements reader may split at additional Unicode separators.
                # Keep their entries visible, citing the physical source line.
                for part in entry.splitlines():
                    raw = part.partition("#")[0].strip()
                    if not raw:
                        continue
                    match = PIN.fullmatch(raw)
                    if not match:
                        if not unresolved:
                            gaps.append(dict(file=index, line=line, reason="unresolved_dependency"))
                            unresolved = True
                        continue
                    packages.append((normalize(match[1]), match[2], index, line))
                    require(len(packages) <= 512, "analysis_limit")
        elif basename in {"pyproject.toml", "package.json", "package-lock.json", "setup.cfg",
                          "pipfile", "environment.yml"} or basename.endswith(".lock"):
            gaps.append(dict(file=index, reason="unsupported_manifest"))
        require(len(inspected) + len(simulated) <= 1024, "analysis_limit")
    return inspected, simulated, packages, gaps


def advisory_matches(feed, packages):
    require(set(feed) == {"as_of", "entries"} and type(feed["entries"]) is list)
    age = (datetime.now(timezone.utc).date() - date.fromisoformat(feed["as_of"])).days
    require(0 <= age <= 30, "advisory_age")
    require(packages, "no_supported_pins")
    affected = set()
    for row in feed["entries"]:
        match = PIN.fullmatch(row) if isinstance(row, str) else None
        require(match)
        name, version = match.groups()
        affected.add((normalize(name), version))
    return dict(as_of=feed["as_of"], checked_pins=len(packages), exact_matches=[
        dict(file=i, line=line) for name, ver, i, line in packages if (name, ver) in affected])


def verify(files, pin, channels, evidence):
    facts, models, packages, gaps = scan(files)
    result = dict(tree_sha256=pin, inspected=facts, simulated=models, gaps=gaps)
    if channels:
        result["evidence_authenticated"] = False
        require(type(evidence) is dict and set(evidence) <= {"tree_sha256", *channels}
                and evidence.get("tree_sha256") == pin, "missing_or_mismatched_evidence")
    for channel in sorted(channels):
        item = evidence.get(channel)
        try:
            require(type(item) is dict)
            if channel == "advisories":
                result[channel] = advisory_matches(item, packages)
            elif channel == "scanner":
                require(set(item) == {"complete", "findings"} and item["complete"] is True)
                require(type(item["findings"]) is int and 0 <= item["findings"] <= 100000)
                result["reported_findings"] = item["findings"]
            else:
                checks = {"consented", "disposable", "synthetic_only", "network_blocked", "complete"}
                require(set(item) == checks | {"outcomes"} and all(item[k] is True for k in checks))
                results = item["outcomes"]
                require(type(results) is dict and set(results) == set(SCENARIOS))
                require(all(v in ("expected", "unexpected") for v in results.values()))
                result["reported_observations"] = results
        except (Stop, ValueError, TypeError):
            gaps.append(dict(channel=channel, reason="evidence_incomplete"))
    result["status"] = "incomplete" if gaps else "manual_review_required"
    return result


def main():
    parser = rev.inventory.Parser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--expect", required=True)
    parser.add_argument("--require", action="append", choices=sorted(CHANNELS), default=[])
    try:
        args = parser.parse_args()
        require(len(set(args.require)) == len(args.require), "duplicate_channel")
        files = rev.pinned(args.target, args.expect)
        evidence = None
        if args.require:
            raw = sys.stdin.buffer.read(65537)
            require(len(raw) <= 65536)
            evidence = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        result = verify(files, args.expect, set(args.require), evidence)
    except Stop as exc:
        result = dict(status="incomplete", reason=str(exc))
    except Exception:
        result = dict(status="incomplete", reason="unreadable_input")
    print(json.dumps(result, ensure_ascii=True))
    return 2 if result["status"] == "incomplete" else 0


if __name__ == "__main__":
    sys.exit(main())
