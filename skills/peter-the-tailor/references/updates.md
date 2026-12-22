# Review an update and plan recovery

Confirm the publisher, repository, subdirectory and immutable revision against the previous trusted source. Check ownership transfers, release history, maintenance of dependencies, license changes and unresolved incidents. Record what evidence is missing. A matching name or version string cannot establish continuity.

Inventory the installed copy **including local edits** and the proposed copy separately with the trusted [inspector](../scripts/inspect_skill.py). Keep each tree digest. On stable local snapshots, compare both pins from a trusted directory.

~~~text
python -I -S -B "<reviewer>/scripts/revisions.py" "<installed>" "<proposed>" --before-hash "<installed tree_sha256>" --after-hash "<proposed tree_sha256>"
~~~

The read-only [comparison](../scripts/revisions.py) accepts folders and ZIPs. Exit 0 provides a comparison for review. A changed signal puts the update on hold until assessed in context. Other changes still need manual review. Exit 2 or absent output means incomplete coverage. Resolve mismatches or inspect independently. Changed files must be UTF-8 text without NULs. The helper allows 20,000 lines per text file on each side and 50,000 across both copies, including unchanged text so it can detect changes in context. The product of line counts for a changed pair may not exceed 4 million.

- Each change identifies a relative path. Each hunk gives one-based starts, line counts and absolute signal lines on both sides. A zero count marks a gap. A context change identifies unchanged text whose signals changed, for example after a referenced file disappeared. Paths may be sensitive. The comparison omits file contents and hostnames.
- Compare actual destinations and data fields privately, even where both sides say `network`. Check changes in privileges, triggers, tracking, charges, ranking, dependencies, scheduled tasks, stored state and defaults. Check removed safeguards. A signal can be quoted text. A new permission or cost can also occur without a signal.
- Review **every file** of the proposal again, including unchanged helpers reached through new instructions. Hold new unrequested tracking. Block confirmed deception. Explain any lost local edits before replacement.

## Carry forward an older tailored copy

For a first repair, retain the original and its digest before making a [separate copy](personalize.md). For an existing copy, including one tailored with Peter 0.2.0, locate the exact upstream version used for that repair. Verify the saved pins with the current trusted inspector. If the local copy has changed since then, account for those edits and review the current copy under a fresh pin. If the base is missing or its identity is uncertain, keep the local copy intact and hold the merge.

Compare the base with both the local copy and the incoming release. For example, an update may fix tied prices while restoring a referral code through a fallback. Trace both changes. Follow the [three-way comparison and repair procedure](reconcile.md) only when requested. On conflict, preserve all three inputs and describe the specific choice. Recheck the entire proposed copy against the local edits and the incoming fixes before considering replacement.

## Replacement and recovery

Only for a separately authorized, eligible replacement, follow the [installation checks](source-and-install.md). Pause use and other writers. On the same volume, prepare a verified inactive proposal and reserve fresh private recovery and quarantine paths outside discovery. Record paths and both digests privately before moving anything.

When updating Peter itself, pin a trusted reviewer outside both slots before moving anything. Keep using that same reviewer for all checks, including recovery.

1. Move the entire installed directory to recovery. Verify the original digest there with `inspect_skill.py --expect`. Stop on a mismatch. Never overwrite an occupied destination.
2. Move the verified proposal into the vacant slot. Verify its digest there before use.
3. On failure or interruption, inspect actual paths and hashes first. Quarantine only a known failed replacement. With the slot empty, recheck the recovery digest, move that directory back and verify the original digest at the restored path. If identity or location is uncertain, leave copies intact, keep use paused and report the unresolved state.

The test suite rehearses interruptions with temporary fixtures. Neither helper performs installation or recovery. Digests cover file names and bytes. Check permissions, streams and other metadata separately.

## Removal

Identify skill-owned configuration, caches, schedules, permissions, external accounts and backups. Explain irreversible effects and remove only authorized items. Protect shared dependencies. Removing the skill folder leaves recovery copies, exports and any separately stored [profile and history](preferences.md) in place. For Peter, confirm the selected context and authorization for each record before deleting it. Verify discovery and residual state afterward. Report what remains and where to find it privately.
