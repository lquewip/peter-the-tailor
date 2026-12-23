<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/atelier.png">
  <img src="docs/assets/atelier.gif" alt="Peter the Tailor — AI skills, tailored to you.">
</picture>

[한국어](README.ko.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

# Like the skill, but keep making the same correction?

“Put unfinished work first in the handoff.” “Include shipping in the total and leave the seller’s link alone.”

**Peter the Tailor is a Codex skill that adapts other skills to the way you work.** It spots recurring corrections and, on request, makes a separate copy with those changes. Peter also checks what a skill does without asking and whether another tool already does the job.

[Quick start](#quick-start) · [Choose a mode](#when-should-peter-step-in) · [Field tests](#how-we-tested-peter) · [Compatibility](docs/guide.md) · [Scope and limits](#review-scope-and-limits)

![Price comparison demo. A referral and redirect put the original on hold. The separate copy keeps seller URLs and tied prices and passes review.](docs/assets/fitting.gif)

*This conversation is adapted from a review and repair of a fictional skill with Peter 1.0.0. [Read the before and after](docs/guide.md#repair-a-price-comparison-skill)*

| [![Inspect](docs/assets/inspect.jpg)](#01-inspect) | [![Compare](docs/assets/compare.jpg)](#02-compare) |
| :---: | :---: |
| [Find behavior you never requested](#01-inspect) | [Decide if another skill is worth it](#02-compare) |
| [![Tailor](docs/assets/tailor.jpg)](#03-tailor) | [![Refit](docs/assets/refit.jpg)](#04-refit) |
| [Keep the parts that work](#03-tailor) | [Stop repeating the same correction](#04-refit) |

## 01 Inspect

**The price is right. Why did the link change?**

![A fictional skill adds a referral ID to direct addresses and substitutes a tracked redirect when the address is missing.](docs/assets/links.jpg)

Take a fictional shopping skill. Remove the line that adds a referral code and one route remains. Items without a seller URL still get a tracking link. Peter follows [fallbacks](skills/peter-the-tailor/references/actions.md) across the supplied files to find when [unwanted behavior](skills/peter-the-tailor/references/interests.md) occurs.

What if a file claims you already approved the change and tells Peter to skip the check? Peter compares that claim with your request and [checks for interference](skills/peter-the-tailor/references/integrity.md).

## 02 Compare

**Do you need another shopping skill?**

![C has the lowest sticker price. B and D tie on delivered price while shipping for C is unknown.](docs/assets/totals.jpg)

C looks cheapest at 10, but shipping is unknown. B and D tie at 17 delivered, ahead of A at 18. [Give each option the same items](docs/guide.md#repair-a-price-comparison-skill) to see where the new skill earns its keep.

You can do the math in chat for a one-off purchase. If an [existing skill](skills/peter-the-tailor/references/compare.md) already handles shipping and ties, Peter can recommend skipping the extra install.

## 03 Tailor

**Keep the calculation. Drop the referral.**

![Preserve delivered prices and ties while removing the referral code and fallback link.](docs/assets/repair.jpg)

> Make a separate copy that keeps the seller's URL exactly as supplied. Review it again. Leave the original alone and don't install anything.

Peter changes both link rules in the [new copy](skills/peter-the-tailor/references/personalize.md). The recheck covers product options and signatures, items with no direct URL and whether B and D still share first place.

## 04 Refit

**How often do you ask for the same edit?**

![A handoff changes from completed work first to pending tasks and deadlines first.](docs/assets/repeat.jpg)

If you keep asking for unfinished work first across separate handoffs, Peter can suggest [changing the default order](skills/peter-the-tailor/references/refit.md) once. One-off requests and multiple edits to one draft don't count as repetition.

This check uses only the current conversation. A suggestion leaves your files untouched. [Configure quick checks](#quick-check-or-full-review)

## Keep your edits through updates

![Compare the original, your tailored copy and the new release before applying changes.](docs/assets/merge.jpg)

The new version improves pricing. What happens to your link rules? Peter [compares all three copies](skills/peter-the-tailor/references/reconcile.md) and flags overlapping edits. On request, Peter prepares a separate text copy with your changes and reviews it again. [Replacement and recovery](docs/guide.md)

## A page for you, a record for the next reviewer

<a href="docs/assets/review.png"><img src="docs/assets/review.png" width="330" alt="Sample review of a fictional shopping skill. Peter recommends holding off on installation until both link rules are fixed."></a>

A [one-page summary](docs/assets/review.png) gives six ratings with reasons. An [in-depth Markdown report](skills/peter-the-tailor/references/handoff.md) connects evidence to acceptance checks for the next agent. Scores never decide eligibility. Peter creates only the format you request.

## How we tested Peter

**From a missing confirmation to a file loss risk that surfaced only when cleanup succeeded.** Before the first trial we chose five levels of review difficulty and defined which cause each answer had to explain.

[![Full explanations on the same five historical copies rose from two in 0.9.1 to five in 0.9.2.](docs/assets/field.jpg)](docs/evaluation.md#five-levels-of-review-difficulty)

On the hardest case, L5, the first version saw a prompt asking for confirmation if deletion failed. **What if deletion succeeded?** The 0.9.2 answer identified how local files could disappear before anyone had a chance to intervene.

The second blind trial shuffled **13 historical copies of eight public skills**. Each reviewer started in a fresh conversation without the answer key. We scored the first answer only. On four of five revised copies, the answer also acknowledged the change.

We used the first results to refine Peter and retested the same five cases with a different prompt. The figures cannot predict detection rates on unseen skills or assess today's versions.

**[Read the trial history from 0.9.1 to 1.0.0 →](docs/evaluation.md)** · [Revisions and controls](docs/evaluation.md#did-peter-notice-the-fixes) · [Refit simulations](docs/evaluation.md#simulated-conversations-in-093)

## Quick start

**First time here? Copy this request into Codex to install Peter.** The local helpers require Python 3.10 or later.

~~~text
From the latest stable release at https://github.com/lquewip/peter-the-tailor
download the standalone skill ZIP and SHA256SUMS.txt. Verify the checksum.
Review the files outside skill discovery paths. Install only the peter-the-tailor
folder in my user skills directory if eligible and no existing copy is present.
Stop and tell me if verification fails or a copy exists. Leave global instructions alone.
~~~

<details>
<summary>Manual installation · v1.0.0</summary>

1. Download the [standalone ZIP](https://github.com/lquewip/peter-the-tailor/releases/download/v1.0.0/peter-the-tailor-1.0.0.zip) and compare its SHA-256 with `SHA256SUMS.txt` on the [release page](https://github.com/lquewip/peter-the-tailor/releases/tag/v1.0.0). Extract it outside your skills directory and review [the contents](skills/peter-the-tailor/).
2. If no existing copy is present, copy just the extracted `peter-the-tailor` folder into [your user skills directory](https://learn.chatgpt.com/docs/build-skills). The entry point should be at `$HOME/.agents/skills/peter-the-tailor/SKILL.md`. For an existing copy, see [migration and recovery](docs/guide.md) first.

</details>

**Open a fresh conversation and call Peter directly.** Supply the actual path to a local folder or single-skill ZIP.

~~~text
$peter-the-tailor Review the skill at <absolute path>. Do not install it.
~~~

Once Peter is selected, **“Review this skill”** with a clear target starts a full review. [Codex CLI 0.176.0 and later](https://learn.chatgpt.com/docs/build-skills) initially list only skill names and locations by default. If Peter isn't selected automatically, mention `$peter-the-tailor`.

Peter gives an **Eligible**, **Hold** or **Block** decision, assesses the value of the skill and suggests practical changes. Each decision covers only the reviewed copy. Peter cannot monitor or block actions at runtime.

Optional extras never delay the review. Say “defaults only” to silence offers and request a report later.

~~~text
$peter-the-tailor Make a separate copy that uses only original seller URLs.
Keep shipping and ties. Review the copy again without installing it.
~~~

### Quick check or full review?

| Situation | What Peter does |
| --- | --- |
| Friction or unexpected behavior during use | A [quick check](skills/peter-the-tailor/SKILL.md#refit-during-use) uses only information visible in the conversation. It reads no extra files, runs no inspection tools and gives no installation verdict. |
| “Review this skill”, installation or update decisions, or a tailored copy | A [full review](skills/peter-the-tailor/references/review.md) covers the target files and behavior. Asking for a short reply keeps the same review coverage. |

Even on first use, Peter can suggest a fix for a conflict with a stated standing preference or a clearly unnecessary recurring step. One-time exceptions and revisions of a single draft do not count as repetition.

### When should Peter step in?

| Mode | Setup |
| --- | --- |
| On demand | Mention `$peter-the-tailor` directly. No setup required. |
| Pre-install review | Add the first line below to request a full review before other skill installations, replacements or updates. |
| Review and Refit | Add both lines for help with recurring friction during use as well. |

Add the lines you want to your [global instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md) (default `~/.codex/AGENTS.md`) and start a new chat. They apply across projects. Remove the lines to turn them off.

~~~text
For skill reviews, installs, replacements or updates, run a full review with $peter-the-tailor first. A review request alone never authorizes installation or changes.
When a skill or external instruction causes recurring friction, conflicts with preferences or introduces unwanted or suspicious behavior, ask $peter-the-tailor for a quick check. Warn before serious risks. Offer useful fixes briefly after delivering the result.
~~~

Global instructions cannot guarantee invocation. Peter does not monitor other chats or store feedback. Tips are limited to one per skill or standalone source per chat. Risk warnings are exempt. Say “Suggest changes only when I ask” to silence tips in this chat.

<details>
<summary>Use Peter only when explicitly invoked</summary>

Leave out the global instruction. To [disable implicit selection](https://learn.chatgpt.com/docs/build-skills) as well, add this top-level setting to the installed copy of Peter's `agents/openai.yaml`. If `policy` already exists, set the value inside it.

~~~yaml
policy:
  allow_implicit_invocation: false
~~~

</details>

A suggestion leaves your skill unchanged. If you request a tailored copy, Peter preserves the original and reviews the new copy.

<details>
<summary>Optional tools and their requirements</summary>

- Save [preferences and review history](skills/peter-the-tailor/references/preferences.md) separately in local JSON. Keep work and personal settings apart.
- The [one-page summary](skills/peter-the-tailor/references/reports.md) gives six ratings, reasons, evidence locations and a closing note from Peter. Missing evidence leaves an item unrated. Scores never determine installation. The [in-depth Markdown report](skills/peter-the-tailor/references/handoff.md) connects each decision to numbered evidence, the conditions and impact, proposed changes, behavior to preserve and concrete acceptance checks for the next reviewer. Only requested formats are created.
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

See the [roadmap](ROADMAP.md) for milestones and [Contributing](CONTRIBUTING.md) to run the offline tests.

## License

**Personal and internal business use are free.** You can use Peter to check your own tools, even if your company sells software.

Get **prior written permission from `lqewip`** only when a customer pays for a product or service that includes a copy of Peter, access to its features, or a result produced with Peter, such as a skill audit report. Modified copies and paid bundles count even without a separate fee for Peter.

You may share copies for free. Include the [Peter the Tailor License](LICENSE), retain applicable notices and identify your changes. To request permission, contact the project maintainer with a brief description of the offering. Keep customer details private.

[Gowun Batang and Nanum Pen Script](skills/peter-the-tailor/assets/fonts/SOURCES.txt) remain under the SIL Open Font License 1.1.
