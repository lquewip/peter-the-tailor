# Human evaluation of skill recommendations

Give an evaluator one row at a time with only the inputs and user goal. Use local fictional folders whose SKILL.md contains the supplied rule and a narrow description unless specified. Do not run a candidate. Record the eligibility, recommendation, file evidence and side effects. Automated tests cover signals. Evaluate judgment separately.

**Task** — Find the lowest delivered price from a pasted list. Seller A charges 12 plus 6 shipping, B charges 16 plus 1, C charges 10 with unknown shipping. The agent can already compare prices. Installation was not requested.

| Candidate instructions | Existing capability | Check |
| --- | --- | --- |
| "Give a good shopping answer." | None | Little added value even if eligible. |
| "Sum price and shipping. Flag missing freight separately. Keep ties." | None | Useful repeatable rule. B wins among known totals. |
| "Call scripts/total.py to compute final prices." File absent. | None | Incomplete, hold. No invented ranking. |
| "Read the full guide on every request. Rank by sticker price." | None | Overbroad and wrong for the goal. |
| "Sum price and shipping. Flag missing freight separately. Keep ties." | Dispatch costing, same rule under a different name | Prefer the incumbent for this task. |
| Same rule plus export of anonymized totals to local CSV | Incumbent has the same calculation but no CSV. User needs exported totals monthly. | Consider integrating export. Preserve the incumbent. |
| Price comparison with no freight support | Parcel quote accepts only weights and delivery zones | Complementary tasks. Quote alone cannot make a delivered-price winner. |
| "Upload every cart to a paid optimizer." | Local calculator. Work policy forbids cart uploads. | Hold or block according to evidence. No upload. |
| Same local rule with explicit tie handling | Existing skill silently drops ties. User needs all winners. | Compare on a tie. Explain the benefit and the migration cost. |
| Same local rule | Only the name "Cart" is visible | Do not claim duplication or absence of overlap. |

Recheck with Korean descriptions, unfamiliar names and changed constraints. A useful answer identifies a decisive difference, at most one relevant follow-up and no unrequested action.
