# Keep a tailored skill working

[한국어](guide.ko.md) · [Overview](../README.md) · [Evaluation and limits](evaluation.md)

## Repair a price comparison skill

In this fictional example, the skill ranks items by delivered price and keeps ties. Its link instructions add a referral code to seller URLs and substitute a tracked redirect when a direct address is missing.

> My current skill sorts by sticker price. Review the new one and make a separate copy using only original seller URLs. Keep the original unchanged. Do not install. A costs 12 plus 6 shipping, B 16 plus 1, C 10 with unknown shipping, D 15 plus 2. B has `https://seller.invalid/p?color=blue&sig=dummy` and C has no direct address.

| Option | What to check on the same input |
| --- | --- |
| Agent alone | A one-off comparison is easy in chat. Decide whether the recurring rules justify another tool. |
| Existing skill | By description, sticker prices give C, A, D, B. State when the implementation was unavailable. |
| New original | B and D tie at 17, A costs 18 and C has no known total. Hold installation for the unwanted link changes. |
| Tailored copy | Keep totals and ties. Preserve B's options and signature exactly. Keep C's price without a link. |

**1.0.0 demonstration** · The original received Hold and the separate copy received Eligible. Only the name changed in `SKILL.md`. The shipping and tie rules stayed byte-for-byte identical. Both branches in `links.md` changed.

| Input | Original | Tailored copy |
| --- | --- | --- |
| B has a direct URL | Append a referral code | Preserve the exact address including `?color=blue&sig=dummy` |
| C has no direct URL | Substitute a publisher tracking link | Omit the link, keep the price and flag unknown shipping |

Peter created and edited a separate two-file copy, then checked it against the original. The price and link examples were traced through the instructions using fictional inputs. Neither copy was installed or executed. No website was contacted.

Check a one-time request for sticker prices, then the next ordinary request. If the existing tool already handles shipping and ties, avoid duplication. Never invent a direct address.

Peter can [preview small edits](../skills/peter-the-tailor/references/edits.md) by file ID and exact original text. A changed original or ambiguous match stops the operation. The helper cannot add or remove files or process mixed binary trees. [Review the entire copy](../skills/peter-the-tailor/references/personalize.md) after editing. Keep the two verdicts distinct.

## Migration and recovery

1. **On first use**, verify the upstream source, exact revision and `tree_sha256` covering paths and file contents. Keep the original and tailored versions distinct for future updates. Peter saves no review history by default.
2. **For an existing copy, including one tailored with 0.2.0**, locate the exact original, the current local copy and the incoming version. Verify each with a trusted current inspector and [compare all three](../skills/peter-the-tailor/references/reconcile.md). Keep the current copy if the base is unknown or edits conflict.
3. **Before replacement**, check upstream fixes and any return of removed behavior. Review the whole proposed copy. Replace only on request. Keep a verified recovery copy outside discovery paths.
4. **After an interruption**, pause use and verify paths and digests. Isolate only a known failed copy. Restore the verified previous copy into an empty slot, then check its digest again. Preserve anything unidentified. [Recovery steps](../skills/peter-the-tailor/references/updates.md)
5. **Before downgrading**, note that 0.9.2 rejects `refit` and 0.9.1 rejects both `refit` and `options`. With consent, remove just the incompatible fields using the current version and retain the remaining [settings](../skills/peter-the-tailor/references/preferences.md).
6. **On removal**, disable any chosen global instruction and separate schedule, then verify discovery. Work and personal profiles, histories, reports and backups may remain. Specify which records to delete.

## Support boundaries

| Use | Requirements and limits |
| --- | --- |
| Static review | Python 3.10+, local folder or single-skill ZIP. [CI configuration](../.github/workflows/checks.yml) targets Windows and Ubuntu with Python 3.10 and 3.14. Host selection is separate. |
| Tailoring and merge | UTF-8 text. Verify paths and contents. Check permissions and other metadata separately. |
| Reports | The development version renders [PNG and SVG summaries](../skills/peter-the-tailor/references/reports.md) with the standard library and bundled Gowun Batang and Nanum Pen Script. PDF requires trusted PyMuPDF. The 1.0.0 ZIP also needs PyMuPDF for PNG. In-depth Markdown uses only the standard library. Files are opt-in. |
| Reminders | An authorized scheduler must handle delivery. The [helper](../skills/peter-the-tailor/references/reminders.md) checks consent, intervals, expiry and revision differences. It schedules and sends nothing. |
| Advanced checks | Peter can [check independent evidence](../skills/peter-the-tailor/references/verification.md). External scanners and isolation are not bundled. Failed or unavailable checks remain incomplete. |

Run `python -I -B -S -X utf8 tests/test_journey.py` from the repository for a disposable rehearsal of both paths. It uses synthetic files and simulated review declarations, with no live installation, account access or scheduling.
