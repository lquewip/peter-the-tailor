# Changelog

## 1.0.1 · 2026-12-29

[Download the standalone skill and checksum](https://github.com/lquewip/peter-the-tailor/releases/tag/v1.0.1).

- Render one-page PNG summaries without PyMuPDF and draw SVG lettering from the same two bundled fonts. If a font is missing or changed, the export stops with a specific error. The PDF option still requires PyMuPDF.

## 1.0.0 · 2026-12-22

First stable release. Download the [standalone skill](https://github.com/lquewip/peter-the-tailor/releases/tag/v1.0.0). The earlier milestones below are included in this release.

- Review one pinned copy, compare its value with existing tools and request a separate tailored copy. Start with [the guide](docs/guide.md) for migration and recovery.
- Stop ambiguous adjacent edits and detect removed instructions returning across files with a UTF-8 byte order mark. Reject embedded project configuration in both editing paths.
- Recognize missing scripts written with relative or Windows paths and handle angle-bracket Markdown destinations. Read individual files against the full digest without repeating signal analysis.
- Align physical line numbers across inventory, comparisons and Python checks. Accept equivalent UTF-8 names and spacing around exact dependency pins.
- Preserve distinct evidence IDs in ratings, leave unknown value unrated and state the limits of reported observations. Reject invalid private record versions before reading or changing the data.
- [Evaluation notes](docs/evaluation.md) distinguish agent trials, helper tests and the limits of host integration.

## 0.9.9 · Development milestone

- Add an optional [Markdown handoff](skills/peter-the-tailor/references/handoff.md) with cited cases, review coverage and acceptance checks independent of sheet limits. The older input format is supported. When migrating a report with `value=Unknown` to 1.0.0, set the value score to `null` and explain what evidence is missing.
- Separate a fixed, six-topic A4 summary from the in-depth Markdown report. Reviewers supply reasons and evidence for each rating. Neither averages nor totals determine eligibility. The optional PDF and PNG renderer uses [bundled typefaces](skills/peter-the-tailor/assets/fonts/SOURCES.txt) under the SIL Open Font License.

- [Preview exact edits](skills/peter-the-tailor/references/edits.md) against a pinned text skill. An explicit write creates a new inactive copy. Recheck the complete copy and compare normal use, a one-time exception and failure paths.
- Separate the value of a skill from installation concerns. When comparing versions, describe the original issue's status independently of other findings. Keep copyable results separate from Refit tips and omit tips for output-only requests.
- Distinguish a link redirect from usage reporting in offline reports. Add [evaluation notes](docs/evaluation.md), [migration guidance](docs/guide.md) and a [recovery rehearsal](tests/test_journey.py) with a 0.2.0 fixture.

## 0.9.3 · Development milestone

- [Refit](skills/peter-the-tailor/references/refit.md) can suggest a scoped fix for recurring corrections, a clear preference conflict or an unnecessary default. One-time exceptions, revisions to one draft and existing rules missed during execution do not count as repetition.
- Quick checks rely on visible context and flag serious risks before action. [Full review](skills/peter-the-tailor/references/review.md) remains mandatory for installation decisions and tailored copies.
- The optional profile field `refit` accepts `suggest` or `on-request`. No background monitoring, feedback storage or automatic changes.
- Before a downgrade, check [profile compatibility](skills/peter-the-tailor/references/preferences.md). Version 0.9.2 rejects `refit`. Version 0.9.1 rejects both `refit` and `options`. Only with explicit consent, use 0.9.3 to replace the selected profile, omitting just the unsupported fields and preserving all other settings.

## 0.9.2 · Development milestone

- A short review request starts a full static review. Optional detail and reports can be requested during or after review. The first offer does not delay the result. The optional profile field `options` accepts `quiet` or `offer`.
- Trace authority changes, possible data loss even on success, package and command compatibility, and failure paths using the [action checks](skills/peter-the-tailor/references/actions.md).
- The inventory now lists `action_checks` when it finds related signals. The [review record](skills/peter-the-tailor/references/integrity.md) needs a disposition for each listed category. Older records missing those checks cannot clear the copy. The helper validates coverage and consistency, while the reviewer verifies meaning.

## 0.9.1 · Development milestone

- Trace claimed approvals, reviewer impersonation, interference and suppressed findings across the reviewed files. Distinguish active instructions from quotations. A confirmed attempt blocks the affected copy.
- Check a reviewer's coverage and decisions against a pinned inventory with [the integrity check](skills/peter-the-tailor/references/integrity.md). Return file identity on individual reads and indicate truncated signal lists.
- [Report generation](skills/peter-the-tailor/references/reports.md) now requires `--target`, `--expect` and an integrity assessment. Review the pinned copy again before migrating an older summary. The renderer validates cited locations and rejects contradictory decisions.
- Protect skill directories from state and report writes. Reject ambiguous helper arguments. Flag unsupported Python source encodings during deeper review.

## 0.9.0 · Development milestone

[Deeper review](skills/peter-the-tailor/references/verification.md) can trace simple Python conditions, compare exact dependency pins with a supplied list and check evidence from separate scans or isolated trials. No sandbox or external scanner is bundled.

## 0.8.0 · Development milestone

A [three-way merge](skills/peter-the-tailor/references/reconcile.md) can preserve local edits in a new inactive text copy. [Optional reminders](skills/peter-the-tailor/references/reminders.md) require a separately authorized host scheduler and source. Peter has no background service.

## 0.7.0 · Development milestone

Request [an offline report](skills/peter-the-tailor/references/reports.md) in English or Korean. HTML, SVG summaries and flow diagrams use the standard library. PDF and PNG need a trusted installation of PyMuPDF.

## 0.6.0 · Development milestone

Opt in to [local preferences and history](skills/peter-the-tailor/references/preferences.md) separately. Personal and work records are isolated. The helper stores plain JSON only on request.

## 0.5.0 · Development milestone

For updates, compare two pinned snapshots with [the update guide](skills/peter-the-tailor/references/updates.md). The helper reports changed lines and signals. Installation and recovery remain separate actions.

## 0.4.0 · Development milestone

For overlap and conflicts, Peter compares relevant alternatives on the same task using available descriptions and authorized evidence. It can suggest keeping, adding, replacing or combining skills.

## 0.3.0 · Development milestone

Peter weighs the benefit over the unaided agent separately from safety. The inventory points to missing files, broad triggers, repeated instructions and cost signals. A reviewer checks their meaning.

## 0.2.0 · Development milestone

First preview of Peter the Tailor for Codex.

- Inventory a local skill folder or ZIP without running the candidate. Identify suspicious paths, hidden files and lines that need review.
- Review data access, instructions, dependencies, referral links, ranking bias and other unwanted behavior. Report installation eligibility separately from repair feasibility.
- On request, tailor a separate copy, compare it with a pinned original and review it again.
- Verify snapshot identity using relative file names and SHA-256 hashes.
- Include the [project license](LICENSE) in both the source and the standalone skill. Internal business use is free. Paid offerings that include Peter, its features or its results require prior written permission.

See the [roadmap](ROADMAP.md) for work planned through 1.0.
