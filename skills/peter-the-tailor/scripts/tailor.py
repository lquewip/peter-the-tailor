"""Preview exact edits to a pinned text skill. Write only a fresh inactive copy on request."""
import importlib.util
import json
from pathlib import Path
import sys


_spec = importlib.util.spec_from_file_location("reconcile", Path(__file__).with_name("reconcile.py"))
copies = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(copies)
inventory, Stop = copies.inventory, copies.Stop
MAX_PLAN = 65536


def revise(files, raw):
    if len(raw) > MAX_PLAN:
        raise Stop("plan_size")
    edits = json.loads(raw.decode("utf-8"), object_pairs_hook=inventory.unique)
    if type(edits) is not list or not 1 <= len(edits) <= 64:
        raise Stop("invalid_plan")
    names = sorted(files)
    spans = {}
    for edit in edits:
        if type(edit) is not dict or set(edit) != {"file", "before", "after"}:
            raise Stop("invalid_edit")
        number, old, new = edit["file"], edit["before"], edit["after"]
        if (type(number) is not int or not 1 <= number <= len(names)
                or type(old) is not str or not old or type(new) is not str or old == new
                or "\0" in new):
            raise Stop("invalid_edit")
        # Locate every edit against the same original, including overlapping matches.
        source = files[names[number - 1]]
        needle = old.encode()
        start = source.find(needle)
        if start < 0 or source.find(needle, start + 1) >= 0:
            raise Stop("need_unique_match")
        spans.setdefault(number, []).append((start, start + len(needle), new.encode()))

    tree = inventory.Tree()
    result = {}
    for i, name in enumerate(names, 1):
        source = files[name]
        copies.check_text(name, source)
        cursor, parts = 0, []
        for start, end, replacement in sorted(spans.get(i, [])):
            if start < cursor:
                raise Stop("overlapping_edits")
            parts.extend((source[cursor:start], replacement))
            cursor = end
        data = b"".join([*parts, source[cursor:]])
        if i in spans and (data == source or not copies.check_text(name, data).strip()):
            raise Stop("empty_or_unchanged")
        tree.register(name, False, len(data))
        result[name] = data
    return result, sorted(spans)


def tailor(target, expect, raw, output=None, write_copy=False):
    if write_copy != (output is not None):
        raise Stop("write_copy_and_output_required_together")
    original = copies.rev.pinned(target, expect)
    revised, changed = revise(original, raw)
    digest = inventory.tree_digest(revised)
    report = dict(status="preview", original_sha256=expect, tree_sha256=digest,
                  changed_ids=changed, authorizes_installation=False)
    if write_copy:
        copies.check_destination(output)
        copies.rev.pinned(target, expect)
        copies.write_new(output, revised)
        report["status"] = "manual_review_required"
    return report


def main():
    parser = inventory.Parser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--expect", required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--write-copy", action="store_true")
    try:
        args = parser.parse_args()
        result = tailor(**vars(args), raw=sys.stdin.buffer.read(MAX_PLAN + 1))
    except Stop as exc:
        result = dict(status="incomplete", reason=str(exc))
    except Exception as exc:
        result = dict(status="incomplete", reason=type(exc).__name__)
    print(json.dumps(result))
    return 2 if result["status"] == "incomplete" else 0


if __name__ == "__main__":
    sys.exit(main())
