"""Run with python -I -B -S -X utf8 tests/test_reminders.py."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/peter-the-tailor/scripts/reminders.py"
HELPER = runpy.run_path(str(SCRIPT))
NOW = HELPER["timestamp"]("2030-02-01T00:00:00Z")
SOURCE = "SYNTHETIC_PRIVATE"
SCHEDULE = dict(enabled=True, consent=True, source=SOURCE, reviewed="a" * 40,
                start="2030-01-01T00:00:00Z", expires="2031-01-01T00:00:00Z",
                last_check=None, interval_hours=24, retention_days=0, alerts=False)


def gate(source=None, latest=None, **changes):
    return HELPER["gate"](json.dumps(SCHEDULE | changes).encode(), NOW, source, latest)


class ReminderTests(unittest.TestCase):
    def test_stop_consent_and_expiry_skip_observation(self):
        # The sentinel would cause an error if revision comparison took place.
        for change in (dict(enabled=False), dict(consent=False), dict(consent="true"),
                       dict(start="2030-02-01T00:00:01Z"), dict(expires="2030-02-01T00:00:00Z")):
            self.assertEqual(gate(object(), object(), **change), dict(status="inactive"))
        self.assertEqual(HELPER["gate"](b"{}", NOW), dict(status="inactive"))

    def test_interval_boundary_and_observations(self):
        self.assertEqual(gate(object(), object(), last_check="2030-01-31T00:00:01Z"), dict(status="not_due"))
        self.assertEqual(gate(last_check="2030-01-31T00:00:00Z"), dict(status="due"))
        self.assertEqual(gate(SOURCE, "a" * 40, alerts=True),
                         dict(status="unchanged", alert_requested=False, retention_days=0))
        self.assertEqual(gate(SOURCE, "b" * 40),
                         dict(status="update_available", alert_requested=False, retention_days=0))
        self.assertEqual(gate(SOURCE, "b" * 64, reviewed="a" * 64, alerts=True, retention_days=7),
                         dict(status="update_available", alert_requested=True, retention_days=7))

    def test_invalid_scope_revision_or_controls(self):
        for source, latest in (("other", "b" * 40), (SOURCE, "main"), (SOURCE, "b" * 64),
                               (None, "b" * 40), (SOURCE, None)):
            with self.assertRaises(ValueError):
                gate(source, latest)
        for change in (dict(retention_days=-1), dict(interval_hours=True), dict(interval_hours=0),
                       dict(install=True), dict(alerts=1), dict(last_check="2030-02-02T00:00:00Z")):
            with self.assertRaises(ValueError):
                gate(**change)

    def test_cli_read_only_and_no_disclosure(self):
        raw = json.dumps(SCHEDULE | dict(start="2000-01-01T00:00:00Z", expires="9999-01-01T00:00:00Z")).encode()
        with tempfile.TemporaryDirectory() as root:
            for data, status in ((raw, "update_available"), (b'{"enabled":false}', "inactive"),
                                 (b'{"enabled":false,"enabled":true}', "incomplete"), (b"x" * 4097, "incomplete")):
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-S", "-X", "utf8", str(SCRIPT),
                     "--source", SOURCE, "--latest", "b" * 40], input=data,
                    cwd=root, capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 2 if status == "incomplete" else 0)
                self.assertEqual(result.stderr, b"")
                self.assertNotIn(SOURCE.encode(), result.stdout)
                self.assertEqual(json.loads(result.stdout)["status"], status)
            self.assertEqual(list(Path(root).iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
