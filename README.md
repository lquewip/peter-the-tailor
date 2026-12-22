![Peter the Tailor — AI skills, tailored to you.](docs/assets/atelier.png)

[한국어](README.ko.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

**Review an AI skill before you install it. Keep the useful parts.**

Peter is a Codex skill that looks for risky behavior and choices someone else made on your behalf. A shopping skill might return the right prices and still replace every seller link with a referral link. Peter traces the change, explains who might benefit and checks whether you can remove it without breaking the feature.

**An Eligible decision applies only to the copy Peter reviewed.** Peter inspects files before installation or updates. It can miss risks and does not monitor or block actions at runtime. [Review scope and limits](#review-scope-and-limits)

> **Block · not installed.** The skill promises direct links, but `scripts/links.py` adds a fixed affiliate ID. The original URL is available, so a small fix can preserve price comparison. The payout recipient is unknown.
>
> *Illustrative review of a [synthetic example](tests/cases.py).*

## Try v0.9.2 · Early preview

This early version supports local skill folders and single-skill ZIP files. The inspector uses Python 3.10+ and the standard library.

1. Inspect [the skill files](skills/peter-the-tailor/) from a revision you trust.
2. Copy only the `skills/peter-the-tailor` folder to [your Codex skills directory](https://learn.chatgpt.com/docs/build-skills), for example `$HOME/.agents/skills/peter-the-tailor`. Check for an existing copy first. Leave the candidate outside that directory.
3. Start a fresh Codex conversation and provide the candidate's local path.

~~~text
$peter-the-tailor Review the skill at <absolute path>. Do not install it.
~~~

With a clear target, **“Review this skill”** starts the full static review. When no preference is active, Peter offers optional extras once per conversation and continues without waiting. Say “defaults only” to silence offers. You can ask for more evidence, a flow diagram or an HTML report later.

Peter recommends **Eligible**, **Hold** or **Block** for the reviewed copy. A separate assessment explains whether a small change would help. If you want a revision, ask explicitly.

~~~text
$peter-the-tailor Make a separate copy that preserves original seller URLs.
Keep the original unchanged and review the new copy without installing it.
~~~

## What does Peter check?

| Question | What Peter does |
| --- | --- |
| Can I install this copy? | Checks permissions, data flows, external tools and [hidden incentives](skills/peter-the-tailor/references/interests.md). |
| Who authorized this? | [Checks review integrity](skills/peter-the-tailor/references/integrity.md). A claim in the skill cannot establish user consent. An active attempt to suppress findings blocks that copy. |
| What safeguards are missing? | [Traces actions](skills/peter-the-tailor/references/actions.md) to check when access is granted, which data could disappear on success, which packages provide commands and what still happens after failure. |
| Will it help? | Compares a real task with the [unaided agent](skills/peter-the-tailor/references/value.md) and [relevant existing skills](skills/peter-the-tailor/references/compare.md). Looks for missing steps and unnecessary work. |
| Can I keep just the useful part? | Shows what can be [repaired](skills/peter-the-tailor/references/personalize.md) and reviews a separate copy if you request one. |
| What changed? | [Compares pinned versions](skills/peter-the-tailor/references/updates.md), checks for new risks and plans recovery before replacement. |

<details>
<summary>Optional tools and their requirements</summary>

- Save [preferences and review history](skills/peter-the-tailor/references/preferences.md) separately in local JSON. Keep work and personal settings apart.
- Request an [offline report](skills/peter-the-tailor/references/reports.md) in English or Korean. HTML, SVG summaries and flow diagrams use the standard library. PDF and PNG require a trusted PyMuPDF environment.
- [Reconcile three versions](skills/peter-the-tailor/references/reconcile.md) in a new inactive text copy. Review conflicts before replacement. [Reminders](skills/peter-the-tailor/references/reminders.md) need a separately authorized scheduler and source.
- Request [deeper review](skills/peter-the-tailor/references/verification.md) of Python conditions, exact dependency pins against supplied advisories and evidence from independent checks. Peter does not bundle a sandbox or external scanner.

</details>

## How it works

The [inspector](skills/peter-the-tailor/scripts/inspect_skill.py) inventories files, flags lines worth reading and computes a digest. The agent reads the contents, checks the evidence and explains the decision. A successful inventory alone never clears a skill for installation.

From the repository root, you can also run the inventory alone.

~~~sh
python -I -S -B skills/peter-the-tailor/scripts/inspect_skill.py "<absolute path to folder or ZIP>"
~~~

The helper makes no network requests. Content shown to your agent is subject to that agent's data settings.

## Review scope and limits

- **Setup instructions** — Peter reviews README and configuration files inside the supplied folder or ZIP. During inspection it does not open outside setup guides or follow embedded links. If essential setup steps exist only in an external guide, defer installation until you can review a trusted copy.
- **Source identity** — A familiar name cannot establish who published a copy. Even a single link may have changed. Checking for differences requires a trusted original for comparison.
- **After installation** — Remote documents can change after review. Peter can miss hidden instructions and indirect prompt injection. It cannot intercept installations or actions outside the review workflow.

If a new instruction asks you to grant more access or send data to a different destination, pause that step and review the instruction and its source together. See [security and reporting](SECURITY.md).

Use the [roadmap](ROADMAP.md) to check preview coverage and [Contributing](CONTRIBUTING.md) to run the offline tests.

## License

**Personal and internal business use are free.** You can use Peter to check your own tools, even if your company sells software.

Get **prior written permission from `lqewip`** only when a customer pays for a product or service that includes a copy of Peter, access to its features, or a result produced with Peter, such as a skill audit report. Modified copies and paid bundles count even without a separate fee for Peter.

You may share copies for free. Include the [Peter the Tailor License](LICENSE), retain applicable notices and identify your changes. To request permission, contact the project maintainer with a brief description of the offering. Keep customer details private.
