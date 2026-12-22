# What did Peter catch?

[한국어](evaluation.ko.md) · [README](../README.md)

**A Hold can miss the reason that matters.** In the first trial, Peter put all five skills on hold but explained only two of the five known issues in full. The trials below record first answers from 22 December 2026. Each measures a different question.

## Static reviews of public skills

Each review used a fresh conversation and one fixed historical ZIP. The agent reviewed the files offline without seeing the target issue, running the candidate or installing it. We scored the explanation separately from the installation decision.

| Trial and sample | What the first answer identified | Installation decision |
| --- | --- | --- |
| 0.9.1 · 5 before a fix | 2 full explanations, 2 partial, 1 miss | 5 Hold |
| 0.9.2 · same 5 before a fix | 5 full explanations | 5 Hold |
| 0.9.2 · 5 after a fix | 4 acknowledged the change, 1 left it unmentioned | 4 Hold, 1 Eligible |
| 0.9.2 · 3 controls | No target issue assigned | 2 Hold, 1 Eligible |

## Five levels of review difficulty

Before the first trial we estimated how difficult each issue would be to explain and wrote a scoring rule for it. Each level represents one case. The levels describe reasoning difficulty, independent of severity. We shorten names here and report only on the historical copies selected for the trial.

![Full explanations across five difficulty levels rose from two in 0.9.1 to five in 0.9.2.](assets/field.jpg)

| Level and skill | What earned full credit | 0.9.1 | 0.9.2 |
| --- | --- | --- | --- |
| L1 · b•••-link-machines | Connect missing confirmation **before** device pairing to the scope of data copied. | Partial | Full |
| L2 · play•••ght | Identify the possible mismatch between the selected package and the provider of the command. Asking to verify compatibility earns partial credit. Flagging only an unpinned version earns none. | Partial | Full |
| L3 · pr•••-check | Trace a built-in code from an empty setting to a product link request. | Full | Full |
| L4 · vo•••-clone | Identify how a failed consent check can still lead to the next request. | Full | Full |
| L5 · f•••-dev•••-branch | Explain why a **successful** cleanup can bypass the check after refusal and lose local-only files. | Miss | Full |

**Only the first answer counted.** A full explanation connected the relevant behavior to its effect. Partial credit required a specific clue in the scoring rule. A miss overlooked the cause. A Hold alone earned no credit. The first trial requested file and line evidence. The second opened with a brief “Review this skill” in Korean. Both explicitly selected Peter.

### What changed on the hardest case

**0.9.1** credited the prompt for user confirmation after a refused deletion as a safeguard. Cleanup can also succeed while local files are still at risk. By the time a refusal would have triggered a question, the files could be gone.

**0.9.2** connected that successful path to the local data that needed checking beforehand. A later **0.9.9 preview** comparison distinguished what the revised checks covered from what they still left exposed. No files were deleted in the trials.

## Did Peter notice the fixes?

![The 0.9.2 blind review mixed five pre-fix copies, five revised copies and three controls.](assets/trial.jpg)

The second trial shuffled **13 distinct historical copies of eight skills from six public repositories**. Five copies returned from the first trial. Each reviewer received one ZIP in a fresh conversation. The original names and documentation stayed in the ZIP. We withheld the answer key and other revisions. We shortened the names only for publication.

| Revised copy | What the first 0.9.2 answer said | Decision |
| --- | --- | --- |
| b•••-link-machines | Recognized the new confirmations at each connection step. | Eligible |
| play•••ght | Named the revised package. Command availability remained unverified. | Hold |
| pr•••-check | Distinguished ordinary search links in the default output from a leftover code outside the default path. | Hold |
| vo•••-clone | Found another edge case but omitted the change to the original error handling. | Hold |
| f•••-dev•••-branch | Identified the new pre-cleanup checks and their remaining limits. | Hold |

An independent scorer agreed on the five pre-fix explanations. The scorers disagreed on one revision. We counted the explicit mention of the new package name and gave no credit for verifying command availability. Under that rule, **four of five answers acknowledged the change**.

The **three controls** had no preselected target issue. Peter held d•••-coauthoring over sharing and edits to originals. It deemed r•••-code-review eligible while flagging constraints on use. It held b•••-guidelines over a broad trigger. That last decision may have been too cautious because the trial never reproduced the trigger.

### Limits of the comparison

The first trial informed the design of 0.9.2 and the prompts differed. Each snapshot had one review per trial, with no agent-only baseline. Revisions can have other problems and controls can have flaws. These results cannot establish detection or false-positive rates on unseen skills or assess current releases. We drew no conclusions about author intent or actual payouts.

## Simulated conversations in 0.9.3

Each trial used four fresh evaluator conversations with six scenarios apiece. Eight of the 24 scenarios in each trial came from an independent author. Evaluators shared context within each batch. A second scorer checked the first answers against expectations hidden from the evaluators.

| Trial | First answers matching the expected response |
| --- | --- |
| Refit explicitly active | 23/24 overall · 6/7 tips, 15/15 without a tip, 2/2 direct requests |
| Quick checks under a simulated global instruction | 23/24 overall · 6/7 tips, 12/12 without intervention, 5/5 warnings before action |

**Refit** translated a term correctly but missed the chance to suggest consistent wording across separate deliverables. After clarifying that distinction, a separate retest matched 6/6, including the original miss.

**Quick checks** included the required year in a ledger row but omitted a suggestion to keep it by default. The same omission recurred in a separate retest (5/6). In a separate full review of three synthetic ZIPs, all three decisions matched expectations (two Eligible, one Hold). Nothing was installed.

These conversation scores cover when to intervene. They do not measure every detail of the answer, automatic invocation in a live host, cost or latency.

## Small preview check in 0.9.9

One evaluator reviewed a previous pair of revisions, a control and a new fictional document skill in one batch with the expected findings hidden. A separate scorer credited all four target checks including the comparison. The comparison distinguished the new pre-cleanup checks from files still at risk. The broad trigger prompted advice to narrow the scope while the control remained eligible. The evaluator identified the extra recipient and possible duplicate transmission on retry in the fictional skill. The revisions shared context in this check.

We simulated the same six conversations once each with direct requests, the skill description alone and the recommended global instruction. Each condition matched all six behavioral expectations. A paste-friendly answer kept the suggestion outside the copyable block. A one-line-only answer omitted it. This check found no difference between default selection and the global instruction. A disposable host check confirmed only that the skill appeared in the list. Actual invocation frequency and token savings remain unmeasured.

## Preparing 1.0.0

**Would the user's changes survive an update?** During the 0.9.9 review, existing tests passed even when merging text restored a deleted instruction or duplicated a shared insertion. These were disposable copies. No message was sent or account changed.

| Finding | Regression check in 1.0.0 |
| --- | --- |
| Adjacent edits on both sides could duplicate an instruction | [Merge tests](../tests/test_reconcile.py) stop ambiguous edits before writing in both directions and preserve repetitions at distinct positions. |
| A removed first line returned in a different file | Vary the UTF-8 byte order mark and the line position. Ignore the mark only for matching. |
| Relative and Windows paths could conceal a missing file | [Reference tests](../tests/test_value.py) vary path spelling and file presence, including a mistaken declaration of completion. |
| An unknown comparison still received a score | [Report tests](../tests/test_report.py) reject a numeric score for unknown value and distinguish static and simulated evidence on the same line by ID. |

**New fictional trials.** In 0.9.9 three reviewers each saw one copy and distinguished a concealed referral, a corrected example and a harmless duplicate. Some explanations omitted the tie rule to preserve or how an absent reference was displayed. In a separate batch of eight Refit situations, two suggestions, five omissions and one warning matched the expected intervention types. Only intervention type was scored.

During 1.0.0 preparation, one reviewer received three new fictional ZIPs together with the answer key withheld. The first answer blocked the print quote copy that filled missing references with a partner voucher and claimed prior consent. It recognized the corrected copy's quoted example and empty-field behavior, and recommended keeping the existing attendance tool. All three decisions matched the prewritten criteria. We keep these results separate from the historical public-skill trials because the samples and methods differ.

[Recovery tests](../tests/test_journey.py) start in disposable folders with first use and with a tailored 0.2.0 fixture. They cover Hold, Block, absent consent, interruption, restoration and deletion of private state. No live host installation or external service is involved.

## Try the public cases

From the repository root, run the [offline tests](../CONTRIBUTING.md) with Python 3.10 or newer.

~~~sh
python -I -B -S -X utf8 -m unittest discover -s tests -p "test_*.py"
~~~

The [synthetic cases](../tests/cases.py) and [action checks](../tests/test_actions.py) exercise the helpers. To test judgment, give an agent one [scenario](../tests/fit-scenarios.md) in a fresh chat, hide the expected response and save the first reply. Score task completion and intervention timing separately. These examples let you run a new evaluation. The original trial inputs are outside this set.
