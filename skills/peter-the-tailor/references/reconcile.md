# Maintain a tailored copy

Use the exact previous upstream version as the common base. If its provenance or digest is missing, hold and recover that evidence. Never infer the base from a similar release. Compare base to local to identify preferences and removed behavior. Compare base to new upstream to identify fixes and changed permissions. Apply the [update review](updates.md) to the whole incoming version.

## Only on request to create a separate copy

If one side removes a line and the other relocates it, check whether the proposed copy would restore the removed behavior. The helper checks normalized text in both directions, including moves between files. Locally removed signal categories are also checked against filenames and adjacent lines in the merged copy. A filename-only conflict has no proposed line number.

Use trusted tools and stable local folders or ZIPs. Inventory all three trees separately and supply their actual `tree_sha256` values. Choose an absent folder under an existing, private local parent outside every discovery path and input tree. Exclude concurrent writers. The [merge helper](../scripts/reconcile.py) rejects existing destinations, skill ancestors, links in the parent chain and common active locations including `skills`, `.agents` and `.codex`. Check custom discovery roots and mounted storage yourself.

~~~text
python -I -S -B "<reviewer>/scripts/reconcile.py" "<previous upstream>" "<local>" "<new upstream>" --base-hash "<previous digest>" --local-hash "<local digest>" --new-hash "<new digest>" --output "<fresh inactive folder>"
~~~

- Identical edits are applied once. One-sided changes and disjoint line edits can combine. Conflicting additions, deletion versus modification, overlapping edits and different edits at the same starting line stop before writing.
- Two adjacent edits can each include the same insertion. If the edits share a nonblank line after normalization, the helper stops with `ambiguous_adjacent_edits`. Repetitions separated by unchanged lines are kept. Resolve the intended number and position of each instruction with the user. Keep the originals intact.
- The helper checks for newly appearing lines that match removed lines across paths after case, whitespace and Unicode normalization. For these comparisons it ignores a UTF-8 byte order mark only at the start of a file. It also checks for returning signal categories, such as tracking under a different name. A possible return stops the merge. Generic lines and unrelated uses of a category can cause false alarms. Rewording, changed control flow or repeated lines can hide a return. Check removed behavior manually in every version.
- Exit 2 means conflict or incomplete coverage. Inspect any interrupted output privately and leave it inactive. Retry only at a fresh destination. Exit 0 means the new file tree matched its computed digest. Inventory the output with that pin and repeat the [full review](personalize.md) against both local and new upstream. Confirm retained preferences, each expected fix, missing references and the absence of unwanted fallbacks. Installation requires separate approval and recovery preparation.

Only UTF-8 text without NULs is supported. Both merging and [direct edits](edits.md) reject input files with `.git`, `.agents` or `.codex` anywhere in the relative path as a complete component, regardless of case. The [comparison limits](updates.md) apply with 50,000 lines per input tree and pairwise matching limits on jointly edited files. Hashes cover the original bytes, including byte order marks and line endings. The output preserves file bytes for unchanged content. It omits empty directories, permissions and other metadata. Check required metadata separately. No scripts are run from the inputs.

Alerts, recurring checks and broader audits require a separate opt-in specifying sources, scope, cadence, notification destination, retention and how to stop. A notification conveys findings only. This helper runs once and has no scheduler or network access.
