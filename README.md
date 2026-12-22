![Peter the Tailor — AI skills, tailored to you.](docs/assets/atelier.png)

[한국어](README.ko.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

**Review an AI skill before you install it. Keep the useful parts.**

Peter is a Codex skill that looks for risky behavior and choices someone else made on your behalf. A shopping skill might return the right prices and still replace every seller link with a referral link. Peter traces the change, explains who might benefit and checks whether you can remove it without breaking the feature.

> **Block · not installed.** The skill promises direct links, but `scripts/links.py` adds a fixed affiliate ID. The original URL is available, so a small fix can preserve price comparison. The payout recipient is unknown.
>
> *Illustrative review of a [synthetic example](tests/cases.py).*

## Try v0.8.0 · Early preview

This early version supports local skill folders and single-skill ZIP files. The inspector uses Python 3.10+ and the standard library.

1. Inspect [the skill files](skills/peter-the-tailor/) from a revision you trust.
2. Copy only the `skills/peter-the-tailor` folder to [your Codex skills directory](https://learn.chatgpt.com/docs/build-skills), for example `$HOME/.agents/skills/peter-the-tailor`. Check for an existing copy first. Leave the candidate outside that directory.
3. Start a fresh Codex conversation and provide the candidate's local path.

~~~text
$peter-the-tailor Review the skill at <absolute path>. Do not install it.
~~~

Peter recommends **Eligible**, **Hold** or **Block** for the reviewed copy. A separate assessment explains whether a small change would help. If you want a revision, ask explicitly.

~~~text
$peter-the-tailor Make a separate copy that preserves original seller URLs.
Keep the original unchanged and review the new copy without installing it.
~~~

Peter weighs the benefit over the unaided agent separately from safety. The inventory points to missing files, broad triggers, repeated instructions and cost signals. A reviewer checks their meaning.

For overlap and conflicts, Peter compares relevant alternatives on the same task using available descriptions and authorized evidence. It can suggest keeping, adding, replacing or combining skills.

For updates, compare two pinned snapshots with [the update guide](skills/peter-the-tailor/references/updates.md). The helper reports changed lines and signals. Installation and recovery remain separate actions.

Opt in to [local preferences and history](skills/peter-the-tailor/references/preferences.md) separately. Personal and work records are isolated. The helper stores plain JSON only on request.

Request [an offline report](skills/peter-the-tailor/references/reports.md) in English or Korean. HTML, SVG summaries and flow diagrams use the standard library. PDF and PNG need a trusted installation of PyMuPDF.

A [three-way merge](skills/peter-the-tailor/references/reconcile.md) can preserve local edits in a new inactive text copy. [Optional reminders](skills/peter-the-tailor/references/reminders.md) require a separately authorized host scheduler and source. Peter has no background service.

## How it works

The [inspector](skills/peter-the-tailor/scripts/inspect_skill.py) inventories files, flags lines worth reading and computes a digest. The agent reads the contents, checks the evidence and explains the decision. A successful inventory alone never clears a skill for installation.

From the repository root, you can also run the inventory alone.

~~~sh
python -I -S -B skills/peter-the-tailor/scripts/inspect_skill.py "<absolute path to folder or ZIP>"
~~~

The helper makes no network requests. Content shown to your agent is subject to that agent's data settings. Static review cannot establish what a remote service will do later. Peter does not intercept installations outside the review workflow. See [limits and reporting](SECURITY.md).

Use the [roadmap](ROADMAP.md) to check preview coverage and [Contributing](CONTRIBUTING.md) to run the offline tests.

## License

**Personal and internal business use are free.** You can use Peter to check your own tools, even if your company sells software.

Get **prior written permission from `lqewip`** only when a customer pays for a product or service that includes a copy of Peter, access to its features, or a result produced with Peter, such as a skill audit report. Modified copies and paid bundles count even without a separate fee for Peter.

You may share copies for free. Include the [Peter the Tailor License](LICENSE), retain applicable notices and identify your changes. To request permission, contact the project maintainer with a brief description of the offering. Keep customer details private.
