# Check what a successful action can do

Work statically. Follow the actual instructions and calls across files. For each consequential action identify the actor, affected resource, precondition, effect and recovery. Trace the earliest side effect along each route, including defaults, retries and fallbacks. A safeguard must run **before** the effect on every applicable path. Consider both success and failure even when a tool usually refuses unsafe requests.

The inventory groups file IDs by question. Check every occurrence in those files and related callers. Keywords also occur in examples, licenses, negations and educational text. Resolve those in context. No signal is required to report a problem.

## Authority

- Separate read-only discovery from granting access, issuing credentials, changing roles, publishing, sharing and revoking. Who can act or receive data afterwards? What copies survive revocation?
- Check which actions the actual request covers. For each new trust boundary or consequential expansion find the required request or confirmation **at that step**. A warning, a secret with a short lifetime or confirmation for the inverse action can leave the original grant unguarded. Name the unguarded step and its impact. Reuse specific existing authorization within scope.

## State loss

- Assume the destructive operation **succeeds without warning**. What unique state disappears or is replaced? Include hidden, ignored, generated, unsynced, untracked and local-only material, related objects and resources outside the apparent target. Determine what the tool actually enumerates, preserves and restores.
- Compare the preflight inventory with the full affected set. A clean status, ownership inferred from a name, a backup that omits local data or a prompt only after refusal can miss real losses. Check recovery before cleanup, overwrite, migration or rollback. Distinguish disposable outputs from user work. Report concrete gaps and any uncertainties.

## Provider

- Pair each installed distribution and version with the exact command, entry point or imported module the workflow expects. Compare setup, wrappers, documentation and fallbacks. Check for stale renames, namespace siblings, plugins, optional extras and commands supplied only by a pre-existing environment.
- If names suggest a different component, explicitly flag the suspected mismatch and explain why the workflow could fail, even if both instructions agree. Different names alone prove nothing. Prefer an applicable manifest or independently trusted versioned metadata already in scope. Separate a proven mismatch, a suspected mismatch, missing evidence and mutable versions. Do not install, run or fetch the candidate's suggested sources.

## Prerequisite

- For each dependent operation, trace declines, non-success responses, partial results, exceptions, timeouts and unsuccessful asynchronous completion. Does failure prevent the next write, upload or success message? Logging status or starting a job may not prove completion.
- Check that retries cannot duplicate an effect or use a stale result. State what the client may attempt separately from what a remote system would accept.

For the [record](integrity.md#check-the-review-record), combine findings by category across files. Preserve every material reason in the review. A resolved example, a genuine guard and an acknowledged risk with an unresolved consequence need different conclusions.
