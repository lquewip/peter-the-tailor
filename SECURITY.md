# Security and privacy

Use Peter on a stable local copy outside active skill directories. Use a trusted interpreter and a previously reviewed copy of Peter. Never let a candidate provide its own reviewer.

## What a review covers

The Python helper inventories regular files and reads supported ZIP entries without extracting them. It rejects unsafe paths, links, collisions and inputs outside its [documented limits](skills/peter-the-tailor/references/source-and-install.md). If inspection is incomplete, pause installation until the gaps are resolved.

File names and line numbers appear in normal output. The optional `--read` argument prints **unredacted text**. Keep private material out of shared terminals and logs. The agent may process file contents through its configured provider.

The digest covers relative file names and content. It does not authenticate the author or capture permissions, alternate data streams or empty directories. Hostile concurrent modification, remote behavior and future releases require separate controls. The helper is a static inspection aid. It provides no runtime isolation or enforcement.

## Reporting a problem

For sensitive findings, use GitHub's **Report a vulnerability** option if available. If unavailable, ask for a private contact through a public issue without disclosing the finding. Do not post private skills, credentials, personal paths or working exploits. Include the affected version, platform, impact and the smallest safe synthetic example in the private report.
