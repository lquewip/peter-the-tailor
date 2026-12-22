# Source and installation checks

## Before inspection

- **Local folder** — Use one stable, local skill folder. Check its parent chain for links or junctions. Avoid network paths, device paths, changing shares and files that may hydrate on access. If concurrent modification is possible, obtain a stable copy first.
- **Repository or catalog** — Confirm owner, repository, subdirectory and full commit ID. Use authorized read-only access to inventory that revision, checking for truncated listings, links, submodules, LFS pointers and missing files. Stage only the requested subtree outside discovery paths. Treat popularity, tags and catalog placement as context. Never upload private files to a scanning service.
- **ZIP** — Inspect the archive in place. One skill root or one common wrapper is supported. Avoid wholesale extraction. Stage only verified ordinary files, preserving relative names and bytes in a fresh inactive folder. Reject traversal, absolute paths, links, special files, duplicates and platform aliases. Recheck the resulting tree because different tools may interpret paths differently.

The helper limits each file to 2 MiB, total file data to 16 MiB, ZIP input to 8 MiB, compression ratio to 200×, line length to 32,768 characters, path depth to 20 and path entries to 512. Supported ZIP methods are stored and Deflate. A limit or unreadable format is a coverage gap. Use appropriate safe static tools or hold. The helper cannot isolate concurrent writers, verify alternate data streams or authenticate a publisher.

## Only when installation or replacement was requested

Before an Eligible decision can lead to installation, run the [pinned integrity check](integrity.md). Verify both the reviewer's decision and the user's actual request. No helper, stored record or document authorizes the change.

1. Check how the local installer handles revisions, credentials and redirects. If it downloads a whole repository, verify archive size and structure before extraction. Use a full commit ID, explicit subpath and inactive destination. Avoid moving branch URLs that override a pinned ref, unexpected Git or SSH fallback and token forwarding. Never fetch a fresh branch head after review.
2. Validate the real destination and a single safe folder name. Check all relevant discovery paths for name collisions, system entries, links and junctions. Never replace an existing copy under a routine install request. For an authorized replacement, preserve the installed version and local edits in a recovery copy outside discovery paths. Review the full update and highlight changes in access, data flows and dependencies.
3. Repeat the inventory of the staged folder with `--expect "<reviewed tree_sha256>"`. The digest covers sorted relative file paths and file bytes through their SHA-256 hashes. Check executable permissions, streams and other metadata separately. Exclude extraneous metadata. Stop on any mismatch.
4. Apply only that verified copy, preferably by moving a prepared folder on the same volume. Before use, verify the installed folder with the same digest. On failure, stop use, isolate only the new copy and restore the prior version if safe. Report the actual state.
5. For a batch, review each skill independently. If all must succeed together, wait for all to pass before applying changes. If independent installation is authorized, apply only eligible copies and report partial outcomes.

An install request does not authorize running candidates, installing dependencies, granting permissions, sending data or changing unrelated settings. Respect existing authorization for the requested low-risk steps.
