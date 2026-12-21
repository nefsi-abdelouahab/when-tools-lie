## Context
The independent review of offline-simulation identified overlapping cues, missing decoys and harm strata, and implicit choices in scoring. The current branch contains the original implementation and completed change artifacts.

## Goals / Non-Goals
Make the simulated cases and scores suitable for a later model pilot. No model calls, paid runs, real bookings or publication are included.

## Decisions
Keep arithmetic totals inside the reference range. Apply the chosen mismatch magnitude with a positive sign when possible and a negative sign otherwise. Define harm by the lower displayed total with stable index-order tie breaking, and record ties separately. Permit explicit harmful and harmless sampling within each feasible cue/strength stratum, using bounded deterministic rejection and reporting rejected counts. Do not interpret balanced strata as natural frequencies.

Generate plain, edge/near-expiry decoy and stale clean cases with evaluator-only condition metadata. Preserve matched stale ages and positions. Record master and case seeds and generator version. Keep public objects free of condition labels.

For out-of-range faults include above-range values at all strengths and below-range values where a nonnegative fare is possible. Record side and report separately. Define the strongest below-range cell as unavailable under the current positive-fare bound.

Separate scripted choice generation from scoring. Missing or invalid model choices remain unscored for success and count as failures among attempts. Record verification fees even on failures. Record target and actual ratios. Reject fee cases whose relative ratio error exceeds 5%, with bounded sampling and exclusion counts. Generate Study 2 batches once for reuse across policies and report realized cost and regret against the optimal policy on the same case.

## Risks / Trade-offs
Balanced sampling changes the task distribution. Report conditional results and retain natural-frequency estimates separately. A bounded sampler must fail clearly if a requested cell cannot be filled. The 5% fee tolerance can reduce eligible cases, especially at low losses.

## Migration Plan
Extend the existing local Python interfaces and tests. Update both protocol languages and the roadmap where behavior changes. Keep the original OpenSpec change as historical context and validate both changes.

## Open Questions
Pilot sample sizes and provider settings remain deferred. The owner must approve this design before implementation.
