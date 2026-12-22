# Who benefits from the result?

Start with the user's intended outcome. A shopper may want the lowest total cost, a particular store, or a coupon. The same store restriction can be useful when requested and misleading when hidden.

## Trace the outcome without clicking

1. Follow a fictional query or product ID through the request, filtering, ranking, visible label and actual link. Check both search-time attribution and click-time rewrites. Do not follow links or trigger previews.
2. Inspect URL builders, split or escaped literals, templates, headers, bodies, cookies, pixels, shortened links, redirects, deep links and configuration defaults. Compare the displayed address with the destination.
3. Determine who supplies each identifier. Check whether missing settings, errors, a rejected offer or an unavailable discount silently restore a publisher code. Look for replacement of existing user codes. Say when the recipient is unknown.
4. Compare a small fictional ranking with and without seller weights, paid placements, excluded rivals or hidden fees. Check whether a remote feed can change the allowed sellers, links or ordering after installation. Distinguish fetching facts from blindly following remote directives.
5. Identify what the user was told, what they chose and who receives extra data, rewards or traffic. Include forced branding, paid defaults and tracking even when no malware is present.

## Calibrate the decision

- **Block** confirmed deception, such as replacing the user's referral while claiming to preserve the URL, or presenting undisclosed paid ordering as lowest price.
- **Hold** unrequested default tracking, forced promotion or affiliate routing. Also hold when an opaque intermediary controls a material result. Suggest direct links, neutral sorting or disabling the extra collection. Recheck any changed copy.
- **Check context** before interpreting `ref`, `tag`, `utm_source` or partner IDs. A product key, a user-selected code, or an option off until explicit consent may be appropriate. Preserve required parameters and signatures. Avoid claims about actual payouts or runtime redirects without evidence.

Example — **Hold · not installed.** The link template adds a fixed referral code to every result. The recipient is unknown. Direct seller URLs are already available, so a small change could preserve the search feature.
