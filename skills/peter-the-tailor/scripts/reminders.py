"""Evaluate one user-approved schedule from stdin. No network, writes or installation."""
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import re
import sys


spec = importlib.util.spec_from_file_location("inspect_skill", Path(__file__).with_name("inspect_skill.py"))
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)

FIELDS = {"enabled", "consent", "source", "reviewed", "start", "expires", "last_check",
          "interval_hours", "retention_days", "alerts"}
REVISION = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")


def require(condition):
    if not condition:
        raise ValueError("invalid_schedule_or_observation")


def unique(pairs):
    require(len(pairs) == len(dict(pairs)))
    return dict(pairs)


def timestamp(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}(-[0-9]{2}){2}T[0-9]{2}(:[0-9]{2}){2}Z", value))
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def gate(raw, now, source=None, latest=None):
    require(len(raw) <= 4096)
    config = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(config, dict))
    if config.get("enabled") is not True or config.get("consent") is not True:
        return dict(status="inactive")
    require(config.keys() == FIELDS)
    start, expiry = timestamp(config["start"]), timestamp(config["expires"])
    require(start < expiry)
    if now < start or now >= expiry:
        return dict(status="inactive")
    hours, days = config["interval_hours"], config["retention_days"]
    require(type(hours) is int and 1 <= hours <= 8760)
    require(type(days) is int and 0 <= days <= 365)
    require(type(config["alerts"]) is bool)
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", config["source"]))
    reviewed = config["reviewed"]
    require(REVISION.fullmatch(reviewed))
    if config["last_check"] is not None:
        last = timestamp(config["last_check"])
        require(start <= last <= now)
        if now - last < timedelta(hours=hours):
            return dict(status="not_due")
    if source is None and latest is None:
        return dict(status="due")
    require(source == config["source"] and latest is not None)
    require(REVISION.fullmatch(latest) and len(latest) == len(reviewed))
    changed = latest != reviewed
    return dict(status="update_available" if changed else "unchanged",
                alert_requested=changed and config["alerts"], retention_days=days)


def main():
    parser = inventory.Parser(description=__doc__)
    parser.add_argument("--source")
    parser.add_argument("--latest")
    try:
        args = parser.parse_args()
        raw = sys.stdin.buffer.read(4097)
        result = gate(raw, datetime.now(timezone.utc), args.source, args.latest)
    except (inventory.Stop, ValueError, TypeError, RecursionError, OSError):
        print(json.dumps(dict(status="incomplete", reason="invalid_schedule_or_observation")))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
