# Road to 1.0

[한국어](ROADMAP.ko.md) · [Overview](README.md)

**1.0.0 · First stable release.** These milestones document the original goals and checks. See [support boundaries](docs/guide.md#support-boundaries), [trial results](docs/evaluation.md) and the [changelog](CHANGELOG.md) for the scope of this release.

## What the user sees

- **Default** — Give a short recommendation, decisive evidence, any important uncertainty and one next step. Keep safety and usefulness separate. A safe but redundant skill can still be worth skipping.
- **When relevant** — Offer one useful follow-up, such as a repair or comparison. No repeated menus, speculative reports or full-library scans.
- **Only by choice** — Generate files, change copies, enable profiles or history, contact external analysis services, schedule checks or send notifications only within the scope the user selects. Keep expensive work off until requested. Preferences never suppress a material warning.

## Milestones

### 0.2.0 · Review a specific copy

Inspect a folder or ZIP, review risks and hidden incentives, assess repair feasibility and optionally tailor a copy. Compare file hashes against the original and re-review the result.

**Check** — A quoted security example is distinguished from an active instruction. A changed file invalidates the old digest. A request for review leaves the candidate intact.

### 0.3.0 · Is it worth installing?

Compare the advertised task with what the files actually deliver and what the agent already does unaided. Check trigger precision, missing steps, failure handling, maintenance burden, unnecessary access, repeated work, paid dependencies and obvious token waste. Flag poor quality even without malicious intent. Reserve detailed cost analysis for requests.

**Check** — For the same task, distinguish a generic prompt, a useful procedure and a broken workflow. Explain when to skip, repair or install. Keep estimates separate from measured usage.

### 0.4.0 · Compare the tools already available

Use relevant names and descriptions first. Read only plausible alternatives within the authorized scope. Compare outcomes on the same task, overlapping triggers, contradictory instructions, permissions, costs and added value. Recommend keeping the current skill, adding the candidate, replacing a skill or integrating a distinct feature. Make changes only on request.

**Check** — Distinguish a duplicate under a different name from a complementary tool. Show which alternative wins for the user's task and why. Disclose gaps in comparison coverage.

### 0.5.0 · Review changes and recovery

Check publisher identity, source continuity and maintenance signals. Compare the installed and proposed versions for new access, destinations, costs, ranking rules, dependencies and persistent changes. Assess uninstall steps, residue and rollback. Recheck the full proposed copy.

**Check** — A routine update that adds tracking is held or blocked with a precise diff. A simulated failed replacement restores the previous copy and its local edits.

### 0.6.0 · Keep preferences under user control

Support opt-in local preferences for language, permissions, costs, promotion, report depth and separate personal and work contexts. Offer to remember explicit corrections. Let users inspect, edit, export, reset or delete their profiles and review history separately.

**Check** — A fresh review saves no profile or history by default. A personal exception never leaks into a work review. Reset removes the saved choice.

### 0.7.0 · Explain more when asked

Keep chat concise. When a finding warrants more context, offer a one-page PDF or image, an in-depth Markdown report, or a data-flow diagram. Generate only the chosen format. Distinguish inferred routes from observed traffic and redact sensitive values. Treat report content as untrusted.

**Check** — The default review creates no report. Requested outputs agree on verdict and evidence. The offline report opens without external requests, active candidate content or exposed secrets.

### 0.8.0 · Maintain a tailored copy

Compare the previous upstream version, local customization and proposed upstream version. Preserve local choices, flag conflicts and keep removed behaviors from silently returning. Support optional new-version alerts, periodic reviews and clearly scoped library audits. Make consent, schedule, stop controls and retention explicit.

**Check** — An upstream fix survives alongside a local preference. A conflicting change pauses the merge. A notification never installs an update. A disabled schedule performs no checks.

### 0.9.0 · Verify difficult cases

Evaluate optional specialist scanners, dependency intelligence, deeper code analysis and isolated simulations. Require explicit consent before sending data or running any candidate in a separate disposable environment. Keep ordinary reviews static. Test delayed triggers and adverse paths with synthetic inputs and controlled services.

**Check** — Missing isolation or a failed integration leaves verification incomplete. A report identifies what was inspected, simulated or actually observed. No real account, secret or production service is needed.

### 0.9.3 · Refit

Use visible context for a quick check of recurring friction, preference conflicts and unexpected behavior. Warn before risky actions and offer useful changes after the result. Keep installation decisions and tailored copies on the full review path.

**Check** — Separate independent tasks from revisions of one draft and one-time exceptions. After an ignored or declined tip, finish the task and refrain from pitching the same skill again in that conversation.

### 0.9.9 · From repair to recovery

Preview text changes to the reviewed original and create a separate copy on request. Distinguish fixes from new concerns. Publish [evaluation notes](docs/evaluation.md) and [compatibility and migration guidance](docs/guide.md).

**Check** — A changed original or ambiguous edit stops the write. Compare one-time overrides and failures, then review the complete copy. Rehearse recovery from first use and from an older tailored copy in disposable folders.

### 1.0.0 · First stable release

Ship once every earlier milestone meets its check. Exercise the whole lifecycle on documented platforms, from first review to comparison, customization, update, rollback and removal. Publish reproducible test cases, coverage gaps, false-positive and missed-case results, migration guidance and recovery instructions.

**Release check** — Repeat the lifecycle from a clean install and a customized 0.2.0 copy. Verify short default answers, optional features off by default, explicit consent boundaries, data deletion and recovery after interrupted updates. Resolve outstanding release-blocking findings before tagging 1.0.
