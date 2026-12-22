"""Merge pinned UTF-8 skill trees into a fresh inactive review folder only."""
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import sys
import unicodedata


_spec = importlib.util.spec_from_file_location("revisions", Path(__file__).with_name("revisions.py"))
rev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rev)
inventory, Stop = rev.inventory, rev.Stop


class Conflict(Exception):
    def __init__(self, reason, path, **details):
        self.report = dict(status="conflict", reason=reason, path=path, **details)


def merge_file(name, base, local, new):
    if local == new or new == base:
        return local
    if local == base:
        return new
    if base is None or local is None or new is None:
        raise Conflict("incompatible_file_changes", name)

    patches = set()
    for rows in (local, new):
        for i, j, k, m in rev.edits(base, rows):
            patches.add((i, j, tuple(rows[k:m])))
    result = []
    cursor = 0
    previous_start = None
    previous_keys = set()
    for start, end, replacement in sorted(patches):
        if start < cursor or start == previous_start:
            raise Conflict("overlapping_edits", name, base_line=start + 1)
        result.extend(base[cursor:start])
        # A shared insertion can be grouped with a different adjacent edit on
        # each side. Without an unchanged line between them, don't guess intent.
        keys = set(normalized_rows(replacement, len(result) + 1))
        keys.discard("")
        if start == cursor and not previous_keys.isdisjoint(keys):
            raise Conflict("ambiguous_adjacent_edits", name, base_line=start + 1)
        previous_keys = keys
        result.extend(replacement)
        previous_start, cursor = start, end
    result.extend(base[cursor:])
    if rev.lines("".join(result).encode()) != result:
        raise Conflict("line_boundary_changed", name)
    return result


def normalized(line, number):
    if number == 1:
        line = line.removeprefix("\ufeff")
    return " ".join(unicodedata.normalize("NFKC", line).casefold().split())


def normalized_rows(rows, first=1):
    return (normalized(line, number) for number, line in enumerate(rows, first))


def signal_entries(tree):
    """Preserve file and adjacent-line context. Path-only matches have no line."""
    files = {name: "".join(rows).encode() for name, rows in tree.items()}
    for name, rows in tree.items():
        for label in inventory.path_signals(name):
            yield (name, None, label), None
        for number, labels in rev.signal_map(name, files, rows).items():
            key = normalized(rows[number - 1], number)
            for label in sorted(labels):
                yield (name, key, label), number


def check_signals(base, local, merged):
    if base == local or local == merged:
        return
    retained = Counter(entry for entry, _ in signal_entries(local))
    lost = Counter(entry for entry, _ in signal_entries(base)) - retained
    labels = {label for _, _, label in lost}
    if not labels:
        return
    for entry, number in signal_entries(merged):
        if retained[entry]:
            retained[entry] -= 1
        elif entry[2] in labels:
            raise Conflict("possible_reintroduction", entry[0], proposed_line=number,
                           signals=[entry[2]])


def check_returns(base, local, merged):
    # Match across paths so a renamed script cannot silently restore a removed line.
    removed = set()
    for name, rows in base.items():
        kept = Counter(normalized_rows(local.get(name, [])))
        for key in normalized_rows(rows):
            if kept[key]:
                kept[key] -= 1
            elif key:
                removed.add(key)
    if not removed:
        return
    for name, rows in merged.items():
        kept = Counter(normalized_rows(local.get(name, [])))
        for number, key in enumerate(normalized_rows(rows), 1):
            if kept[key]:
                kept[key] -= 1
                continue
            if key in removed:
                raise Conflict("possible_reintroduction", name, proposed_line=number, signals=[])


def check_text(name, data):
    if any(part.casefold() in (".git", ".agents", ".codex") for part in name.split("/")):
        raise Stop("embedded_configuration")
    text = inventory.decode(data)
    if text is None or (name.lower().endswith((".py", ".pyw")) and not inventory.python_utf8(data)):
        raise Stop("requires_format_review")
    for _ in inventory.checked_lines(text):
        pass
    return text


def read_tree(path, pin):
    tree = {}
    remaining = 50000
    for name, data in rev.pinned(path, pin).items():
        check_text(name, data)
        tree[name] = rev.lines(data)
        remaining -= len(tree[name])
        if remaining < 0:
            raise Stop("diff_line_limit")
    return tree


def merge(base, local, new):
    merged = {}
    check = inventory.Tree()
    files = {}
    for name in sorted(base.keys() | local.keys() | new.keys()):
        rows = merge_file(name, base.get(name), local.get(name), new.get(name))
        if rows is not None:
            data = "".join(rows).encode()
            check_text(name, data)
            check.register(name, False, len(data))
            merged[name], files[name] = rows, data
    check_returns(base, local, merged)
    # A locally moved line may have been removed intentionally by upstream.
    check_returns(base, new, merged)
    check_signals(base, local, merged)
    return files


def check_destination(output):
    if not output.is_absolute() or output.anchor.startswith(("//", "\\\\")) or not output.name:
        raise Stop("absolute_local_path_required")
    inventory.check_name(output.name)
    if output.name.casefold() in ("skills", ".agents", ".codex", ".git"):
        raise Stop("inactive_destination_required")
    inventory.safe_output_parent(output.parent)
    if os.path.lexists(output):
        raise Stop("fresh_destination_required")


def write_new(output, files):
    check_destination(output)
    pin = rev.digest(files)
    output.mkdir(mode=0o700)
    created = []
    directories = [output]
    try:
        for name in sorted(files, key=lambda n: n == "SKILL.md"):
            target = output / name
            for parent in reversed(target.parents):
                if output in parent.parents and parent not in directories:
                    parent.mkdir(mode=0o700)
                    directories.append(parent)
            with target.open("xb") as stream:
                created.append(target)
                stream.write(files[name])
        inventory.inspect(output, pin)
    except Exception:
        # Only remove entries created by this call. Never recursively delete a path.
        for target in reversed(created):
            target.unlink()
        for directory in reversed(directories):
            directory.rmdir()
        raise
    return pin


def main():
    parser = inventory.Parser(description=__doc__)
    for name in ("base", "local", "new"):
        parser.add_argument(name)
        parser.add_argument(f"--{name}-hash", required=True)
    parser.add_argument("--output", type=Path, required=True)
    try:
        args = parser.parse_args()
        files = merge(read_tree(args.base, args.base_hash), read_tree(args.local, args.local_hash),
                      read_tree(args.new, args.new_hash))
        pin = write_new(args.output, files)
        result = dict(status="manual_review_required", tree_sha256=pin,
                      base_sha256=args.base_hash, local_sha256=args.local_hash, new_sha256=args.new_hash)
    except Conflict as exc:
        result = exc.report
    except Stop as exc:
        result = dict(status="incomplete", reason=str(exc))
    except Exception as exc:
        result = dict(status="incomplete", reason=type(exc).__name__)
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result["status"] == "manual_review_required" else 2


if __name__ == "__main__":
    sys.exit(main())
