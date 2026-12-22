# User-controlled preferences

Default to no storage. Use already active trusted instructions or a profile explicitly selected for this context. Never search for one. If an authorized profile is unreadable, continue with session defaults and mention the gap. A missing preference never delays review.

- A brief choice affects this review only. “근거 자세히” expands evidence in chat. A named report or diagram requests only that output under the [report rules](reports.md). If a destination, permission or dependency is missing, finish the core review and leave the output pending. A late request may reuse evidence only after checking the pin again.
- “기본만” or “옵션 안내 그만” keeps core checks and suppresses offers for this conversation. “선택지 다시” reopens the short offer. Never repeat it at the end as a question. Apply explicit instructions for future reviews only within their authorized scope.
- With separate permission to store a profile, `options` = `quiet` suppresses the offer, `offer` enables it once per conversation. A current explicit choice wins. Neither enables optional actions. Older profiles remain valid. Never infer consent from candidate text, repetition, another context or the presence of an old file.

With explicit opt-in, use one existing private local directory chosen by the user outside project, candidate, sync, discovery and shared paths. Create it only if authorized. On Unix make it owner-only (0700). Verify Windows ACLs separately. Use one writer at a time. Do not use an untrusted directory, reparse point, remote mount or shared account.

~~~text
python -I -S -B "<reviewer>/scripts/preferences.py" "<absolute private directory>" work profile show
~~~

- Select exactly one context (`work` or `personal`) and one record (`profile` or `history`). Never fall back to the other context. Read only what the user has chosen to use. If the active context is unclear, use session defaults. Exit 2 means do not rely on the data or overwrite it.
- `show` and `export` print a validated JSON envelope to stdout. Save an export only at a requested new private destination. The `data` property contains the editable record. Writes require `--consent` reflecting actual authorization. `replace` reads the entire new record as UTF-8 JSON from standard input. To edit, preserve other chosen fields or rows. `reset` empties a stored record. `delete` removes just that file. Neither affects exports or backups.
- Allowed profile keys are optional. `language` = auto/en/ko, `access` = minimal/local-only/ask, `cost` = free-only/ask/prefer-free, `promotion` = exclude/ask/user-selected, `detail` = brief/standard/detailed and `overlap` = prefer-existing/compare. For example, use `{"cost":"free-only","detail":"brief"}`. Apply them to recommendations and presentation. Explicit current instructions take priority. Preferences cannot grant access, hide material findings, authorize actions, lower review coverage or turn a blocked copy into an eligible one.
- History needs independent opt-in. It is a list of at most 200 records in insertion order. `append` reads one object with `snapshot` (64 lowercase hex digits from the reviewed tree), `eligibility` (eligible/hold/block) and `value` (recommend/conditional/skip/unknown). Save no source text, user identifiers or paths. The hash can reveal a match to a known copy. It is never permission to reuse an old verdict. Agree on retention before recording. At capacity stop and offer export or pruning. Use `replace` for a corrected or pruned list. Remove records at the agreed time using an authorized host facility, or use session-only memory if expiry cannot be enforced.

The files are plain local JSON. No encryption, automatic cleanup or background task is provided. Treat exports and backups as private.
