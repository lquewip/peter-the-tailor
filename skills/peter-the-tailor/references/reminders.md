# Optional reminders and bounded audits

Default to a single review. Never infer ongoing permission from installation, a candidate file, an old report or a request to check once. Without an authorized scheduler, offer a manual check and say that nothing is scheduled.

## Connect an existing scheduler only on request

Agree on one verified publisher, repository, subdirectory and release channel per source ID. Specify what may be read, whether network access is allowed, cadence, expiry, alert destination, retained fields and stop controls. Keep the ID mapping and schedule in trusted private scheduler storage outside candidate directories. Record the user's approval there. Treat a changed source or expanded scope as a new decision.

Pass one UTF-8 JSON object on standard input to the trusted [offline helper](../scripts/reminders.py). The example is disabled. Use actual UTC timestamps and an independently verified, full lowercase revision ID or tree digest. The helper accepts up to 4,096 bytes, 1–8,760 hours between checks and 0–365 days of retention.

~~~json
{
  "enabled": false,
  "consent": false,
  "source": "example-release",
  "reviewed": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "start": "2030-01-01T00:00:00Z",
  "expires": "2030-04-01T00:00:00Z",
  "last_check": null,
  "interval_hours": 168,
  "retention_days": 0,
  "alerts": false
}
~~~

1. Run the first command **before** reading any candidate, checking for a release or contacting a service. Only `due` permits the separately authorized check. Stop on `inactive`, `not_due`, errors or missing output. The first run is due at the start time. Expiry is exclusive.
2. For a local periodic review, inspect only the agreed snapshot. For version checks, obtain one immutable ID from the approved source, then run the second command with refreshed schedule data, the same source ID and the observed revision. Do not mix Git IDs and tree digests. The helper compares 40- or 64-digit hexadecimal identities. It cannot authenticate a source, prove chronology or verify that a release is safe.

~~~text
python -I -S -B "<reviewer>/scripts/reminders.py"
python -I -S -B "<reviewer>/scripts/reminders.py" --source "<source ID>" --latest "<observed revision>"
~~~

3. Treat `update_available` as a difference requiring review. Check continuity and possible downgrades. Notify only if `alert_requested` is true and the approved recipient and consent are still current. Avoid repeats for the same observation within the agreed retention window. An alert never approves an installation, fetch of candidate contents or change of baseline.
4. Serialize runs per source. Have the scheduler record the actual UTC check time, including failed attempts, so retries respect the interval. Keep only necessary schedule state. Zero retention means no review history. Enforce expiry and deletion in scheduler storage and logs. The helper saves nothing, schedules nothing, sends nothing and never contacts a source.
5. To stop, disable the scheduler job and set `enabled` or `consent` to false. Cancel pending work and alerts, confirm the gate returns `inactive` and remove authorized state per the retention agreement. A restart requires fresh permission.

## One-time library audit

Agree on explicit skill IDs or roots, exclusions, maximum count, access and output before reading. Start with authorized metadata. Inventory each selected tree independently and report coverage, unsupported entries, skipped sources, overlapping triggers and per-copy findings. Pause at the agreed limit. An audit never creates a recurring job or authorizes edits, installs, uploads or notifications.
