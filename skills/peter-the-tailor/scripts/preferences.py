"""Manage one explicitly selected private profile or history. No auto-discovery."""
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


spec = importlib.util.spec_from_file_location("inspect_skill", Path(__file__).with_name("inspect_skill.py"))
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)

OPTIONS = {
    "language": ("auto", "en", "ko"),
    "access": ("minimal", "local-only", "ask"),
    "cost": ("free-only", "ask", "prefer-free"),
    "promotion": ("exclude", "ask", "user-selected"),
    "detail": ("brief", "standard", "detailed"),
    "overlap": ("prefer-existing", "compare"),
    "options": ("quiet", "offer"),
    "refit": ("suggest", "on-request"),
}
HISTORY_FIELDS = {
    "eligibility": ("eligible", "hold", "block"),
    "value": ("recommend", "conditional", "skip", "unknown"),
}
LIMIT = 65536


def require(condition):
    if not condition:
        raise ValueError


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def valid(kind, value):
    if kind == "profile":
        require(isinstance(value, dict))
        require(all(k in OPTIONS and v in OPTIONS[k] for k, v in value.items()))
    else:
        require(isinstance(value, list) and len(value) <= 200)
        for record in value:
            require(isinstance(record, dict) and set(record) == set(HISTORY_FIELDS) | {"snapshot"})
            require(re.fullmatch("[0-9a-f]{64}", record["snapshot"]))
            require(all(record[k] in options for k, options in HISTORY_FIELDS.items()))
    return value


def checked(path, directory):
    info = path.lstat()
    require(not getattr(info, "st_file_attributes", 0) & 0x400)
    if directory:
        require(stat.S_ISDIR(info.st_mode))
    else:
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= LIMIT)
    if os.name == "posix":
        require(info.st_uid == os.getuid() and not info.st_mode & 0o077)


def private_directory(root):
    require(root.is_absolute() and not root.anchor.startswith(("\\\\", "//")))
    require(root != Path(root.anchor) and ".." not in root.parts)
    inventory.safe_output_parent(root)
    checked(root, True)


def parse(data):
    require(len(data) <= LIMIT)
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def handle(args):
    write = args.action not in ("show", "export")
    require(not write or args.consent)
    private_directory(args.root)
    path = args.root / f"peter-{args.context}-{args.kind}.json"
    empty = {} if args.kind == "profile" else []
    header = {"format": 1, "context": args.context, "kind": args.kind}
    value = empty
    try:
        checked(path, False)
    except FileNotFoundError:
        exists = False
    else:
        exists = True
        existing = parse(path.read_bytes())
        require(isinstance(existing, dict) and type(existing.get("format")) is int
                and existing == {**header, "data": existing.get("data")})
        value = valid(args.kind, existing["data"])
    if not write:
        return {**header, "stored": exists, "data": value}
    if args.action == "delete":
        if exists:
            path.unlink()
        return {"status": "deleted" if exists else "absent"}
    if args.action == "reset":
        if not exists:
            return {"status": "absent"}
        value = empty
    else:
        incoming = parse(sys.stdin.buffer.read(LIMIT + 1))
        if args.action == "append":
            require(args.kind == "history")
            value = valid("history", value + [incoming])
        else:
            value = valid(args.kind, incoming)
    payload = json.dumps({**header, "data": value}, separators=(",", ":")).encode()
    require(len(payload) <= LIMIT)
    fd, temporary = tempfile.mkstemp(dir=args.root, prefix=".peter-")
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(payload)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return {"status": "saved", "items": len(value)}


def main():
    parser = inventory.Parser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("context", choices=["personal", "work"])
    parser.add_argument("kind", choices=["profile", "history"])
    parser.add_argument("action", choices=["show", "export", "replace", "append", "reset", "delete"])
    parser.add_argument("--consent", action="store_true")
    try:
        result = handle(parser.parse_args())
    except (inventory.Stop, ValueError, TypeError, OSError, RecursionError):
        print('{"status":"incomplete","reason":"check_private_store_input_and_consent"}')
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
