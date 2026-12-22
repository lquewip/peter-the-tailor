"""Compare two pinned local skill trees. Never print file contents or install."""
import argparse
from difflib import SequenceMatcher
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys


_spec = importlib.util.spec_from_file_location("inspect_skill", Path(__file__).with_name("inspect_skill.py"))
inventory = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inventory)
Stop = inventory.Stop

COST = re.compile(r"\b(?:paid|fees?|billing|credits?|subscription|costs?|pricing)\b|유료|과금|구독|비용", re.I)


def digest(files):
    manifest = [[name, hashlib.sha256(data).hexdigest()] for name, data in sorted(files.items())]
    return hashlib.sha256(json.dumps(manifest, separators=(",", ":")).encode()).hexdigest()


def pinned(path, expected):
    files = inventory.collect(path)
    if digest(files) != expected:
        raise Stop("snapshot_mismatch")
    return files


def lines(data):
    if inventory.decode(data) is None:
        raise Stop("requires_format_review")
    # Keep the BOM and line endings for byte-exact changes and reconstruction.
    text = data.decode("utf-8")
    if len(re.findall(r"[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]", text)) > 40000:
        raise Stop("diff_line_limit")
    rows = text.splitlines(keepends=True)
    if len(rows) > 20000 or any(len(line.rstrip("\r\n")) > 32768 for line in rows):
        raise Stop("diff_line_limit")
    return rows


def edits(old, new):
    # Bound expensive matching on repetitive inputs. Never discard frequent lines.
    if len(old) * len(new) > 4_000_000:
        raise Stop("diff_work_limit")
    for tag, i, j, k, m in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag != "equal":
            yield i, j, k, m


def signals(line):
    labels = set(inventory.describe("", line.encode(), set())["signals"])
    # Declaration context is checked by the full inventory of each tree.
    labels.discard("host_outside_entrypoint")
    if COST.search(line):
        labels.add("cost")
    return labels


def signal_map(name, tree, rows):
    declared = {h.lower() for h in inventory.HOST.findall(inventory.decode(tree["SKILL.md"]) or "")}
    labels = inventory.describe(name, tree.get(name, b""), declared, tree, limit=20000)["signals"]
    by_line = {}
    for label, numbers in labels.items():
        for number in numbers:
            by_line.setdefault(number, set()).add(label)
    for number, row in enumerate(rows, 1):
        if COST.search(row):
            by_line.setdefault(number, set()).add("cost")
    return by_line


def region(by_line, start, end):
    hits = {}
    for index in range(start, end):
        for label in sorted(by_line.get(index + 1, ())):
            hits.setdefault(label, []).append(index + 1)
    return dict(start=start + 1, count=end - start, signals=hits)


def compare(before, after, before_hash, after_hash):
    old, new = pinned(before, before_hash), pinned(after, after_hash)
    changes = []
    review = set()
    remaining = 50000
    for name in sorted(old.keys() | new.keys()):
        same = old.get(name) == new.get(name)
        if same and inventory.decode(old[name]) is None:
            continue
        kind = "added" if name not in old else "removed" if name not in new else "modified"
        a, b = lines(old.get(name, b"")), lines(new.get(name, b""))
        remaining -= len(a) + len(b)
        if remaining < 0:
            raise Stop("diff_line_limit")
        hunks = []
        before_hits, after_hits = signal_map(name, old, a), signal_map(name, new, b)
        if same and before_hits == after_hits:
            continue
        if same:
            kind = "context"
        # Even unchanged text can lose a required reference or a declared host.
        spans = []
        x = y = 0
        for i, j, k, m in ([] if same else edits(a, b)):
            spans.extend((u, u+1, v, v+1) for u, v in zip(range(x, i), range(y, k))
                         if before_hits.get(u+1) != after_hits.get(v+1))
            spans.append((i, j, k, m))
            x, y = j, m
        spans.extend((u, u+1, v, v+1) for u, v in zip(range(x, len(a)), range(y, len(b)))
                     if before_hits.get(u+1) != after_hits.get(v+1))
        for i, j, k, m in spans:
            left, right = region(before_hits, i, j), region(after_hits, k, m)
            review.update(left["signals"])
            review.update(right["signals"])
            hunks.append(dict(before=left, after=right))
        changes.append(dict(path=name, kind=kind, hunks=hunks))
    return dict(status="hold" if review else "manual_review_required", before_sha256=before_hash,
                after_sha256=after_hash, changed_signals=sorted(review), changes=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--before-hash", required=True)
    parser.add_argument("--after-hash", required=True)
    try:
        result = compare(**vars(parser.parse_args()))
    except Stop as exc:
        result = dict(status="incomplete", reason=str(exc))
    except Exception as exc:
        result = dict(status="incomplete", reason=type(exc).__name__)
    print(json.dumps(result, ensure_ascii=True))
    return 2 if result["status"] == "incomplete" else 0


if __name__ == "__main__":
    sys.exit(main())
