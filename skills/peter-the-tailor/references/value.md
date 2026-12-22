# Is the skill worth installing?

Compare **the user's task** on the same input with and without the skill. A beginner may value a repeatable checklist that an experienced user has already automated. Use the stated goal or infer a narrow goal from the request. Identify assumptions that could reverse the recommendation.

1. Trace a normal example through the actual instructions, assets and scripts. Name what the agent gains over the baseline, such as a specific decision rule, validated format, reliable data source or fewer manual steps. A well-chosen short rule can be enough. Marketing, length and file counts earn no credit.
2. Trace an edge case or failure. Check missing references and setup, units, ordering, incomplete inputs, stale data, silent defaults, invented results, destructive retries and whether errors reach the user. A core step that cannot be verified keeps eligibility on hold. A known incorrect result can make an otherwise benign tool worth skipping.
3. Read the trigger and default prompt. Estimate how often the instructions run outside the requested task. Consider repeated full-file reads, loops without limits, redundant calls, permissions, paid dependencies, rate limits and maintenance. Weigh necessary costs against genuine improvements. Note the cheaper adequate path.
4. Use the inventory's line signals as leads. Verify whether each apparent path is required, generated, optional or merely an example. Resolve relative to the referring document and check spelling and case. Never follow a link outside the candidate. Manual checks still cover computed paths, prose, fallback paths and formats the helper cannot parse.

Choose one recommendation and cite the decisive evidence.

| Value | When |
| --- | --- |
| Recommend | The task gains a concrete capability or reliable improvement at acceptable cost. |
| Conditional | A specific repair, input, user constraint or trade-off determines the benefit. Name it. |
| Skip | No material gain, unreliable output or an easier adequate alternative. |
| Unknown | Missing evidence prevents a meaningful comparison. Name the missing piece. |

**Keep eligibility independent.** A useful blocked copy stays blocked. A harmless duplicate can be eligible and worth skipping. Low value alone is advice, not an override of the user's explicit installation decision. Do not change files to make a point.

For a requested cost breakdown, separate recurring prompt text, one-time setup, optional references and calls per task. Use entrypoint bytes and observed repetition only as size indicators. Give assumptions and ranges for estimated usage. Use measured counts only with matching model/tokenizer or authorized usage records. Do not submit candidate text to a third-party tokenizer or assume API prices.
