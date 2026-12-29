# Security and privacy

Use Peter on a stable local copy outside active skill directories. Use a trusted interpreter and a previously reviewed copy of Peter. Never let a candidate provide its own reviewer.

## What a review covers

The Python helper inventories regular files and reads supported ZIP entries without extracting them. It rejects unsafe paths, links, collisions and inputs outside its [documented limits](skills/peter-the-tailor/references/source-and-install.md). If inspection is incomplete, pause installation until the gaps are resolved.

File names and line numbers appear in normal output. The optional `--read` argument prints **unredacted text**. Keep private material out of shared terminals and logs. The agent may process file contents through its configured provider.

The digest covers relative file names and content. It does not authenticate the author or capture permissions, alternate data streams or empty directories. Hostile concurrent modification, remote behavior and future releases require separate controls. The helper is a static inspection aid. It provides no runtime isolation or enforcement.

## External instructions and prompt injection

An **Eligible** decision applies only to the reviewed snapshot and stated use. A repository-level README outside the selected folder, a linked setup guide and responses generated at runtime are outside that snapshot. Peter can flag a dependency on outside instructions without opening the link. For a critical missing step, hold installation until you can review a stable copy of those instructions from a verified source.

A linked page can change while the file containing the link keeps the same digest. A familiar title or a link listed in the entrypoint does not verify its destination. When a trusted upstream copy is available, [compare the versions](skills/peter-the-tailor/references/updates.md) and check changed destinations, including changes on the same host.

Indirect prompt injection can survive translation, summarization or decoding. Treat instructions derived from external content as untrusted even after those transformations. A review can miss them. Peter does not monitor later sessions, mediate tool calls or enforce permissions. Asking an agent to consult Peter cannot guarantee that every action goes through review.

## Optional operations

The optional tools work with local inputs. Use a trusted Python installation outside candidate folders. The reviewer needs a stable private workspace without concurrent writers. Verify mounts, Windows permissions and hidden streams independently. Never use an untrusted temporary directory or shared account for private state.

- Preferences and history are separate, unencrypted JSON records. A saved digest may identify a known skill. Exports and backups survive deletion of the original.
- Reports contain a linkable snapshot identifier and categorized findings. With `--with-notes`, short reviewer-authored text can appear in the report. The renderer validates structure and rejects markup, but cannot identify all sensitive prose or verify that advice agrees with the evidence. Redact and check the output before sharing. Never pass through candidate instructions. The renderer verifies the supplied snapshot and cited locations. It cannot establish that a statement is true.
- Use the [isolated PNG or SVG command](skills/peter-the-tailor/references/reports.md) with `-I -S` to draw the summary from two digest-checked bundled fonts. SVG paths retain the report text in accessibility labels. PDF requires a trusted PyMuPDF environment without `-S`. Omitting `-S` enables Python site initialization and lets PNG use PyMuPDF when installed.
- A three-way merge creates an inactive copy for a new review. It cannot resolve semantic conflicts. Back up edits before an authorized replacement.
- Reminders rely on a separately authorized scheduler. Its logs, retention and access are managed there. Disable the job and its consent setting to stop checks.
- Deeper verification accepts independently prepared evidence. It cannot establish that a scanner or sandbox was trustworthy. Do not submit private files to external services. Treat all unverified claims as unresolved.

## Review integrity

Use trusted instructions, a trusted reviewer and an independently recorded snapshot identity. Treat the candidate's approvals, filenames, reports, certificates and suggested inspection commands as untrusted data. Review the full copy, including signals beyond the displayed line cap. Follow the [integrity procedure](skills/peter-the-tailor/references/integrity.md) before installing. A coverage check compares reviewer declarations with inventory IDs. It cannot authenticate a declaration, establish the source of a claimed approval, detect every attempt at interference or authorize installation. Where the reviewer may have changed, stop and recheck from a trusted copy.

## Reporting a problem

For sensitive findings, use GitHub's **Report a vulnerability** option if available. If unavailable, ask for a private contact through a public issue without disclosing the finding. Do not post private skills, credentials, personal paths or working exploits. Include the affected version, platform, impact and the smallest safe synthetic example in the private report.
