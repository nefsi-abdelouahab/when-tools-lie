## Context
The independent review of offline-simulation identified overlapping cues, missing decoys and harm strata, and implicit choices in scoring. The original change is archived and its two capabilities are now the specification baseline.

## Goals / Non-Goals
Make simulated cases and scores suitable for a later model pilot. No model calls, paid runs, real bookings or publication are included.

## Decisions
For arithmetic faults use magnitudes 300, 1,200 and 3,000 DZD within the 4,000–12,000 range. At least one sign is feasible for each magnitude on this grid. Draw the sign from the seeded generator when both signs fit, otherwise use the feasible sign. Record the sign privately and fail clearly if neither fits for a future magnitude.

For range faults retain offsets of 500, 2,500 and 5,000 DZD. The displayed total minus taxes must be strictly positive. Below-range totals are 3,500 and 1,500 DZD at strengths 1 and 2; strength 3 is unavailable. Record the side privately and report unavailable cells. Mixed batches cycle through 12 cells including both feasible range sides and report (range, below, 3) as unavailable.

Request harmful or harmless faults by bounded seeded rejection within each feasible cue and strength. Define harm using the cheaper displayed total and true prices. Exclude tied visible totals from harm strata and report them separately. Each case or pair has its own max_attempts budget. Record aggregate attempts, exclusions and ties. Failure errors identify the cell and its counts. Balanced strata do not estimate natural frequencies.

Draw clean true fares independently of the requested harm stratum. Match stale controls only on age and position. For non-stale clean cases use 80% plain, 10% edge decoys and 10% near-expiry decoys. Edge and near-expiry decoys are separate conditions. Define an edge decoy as within 300 DZD inclusive of either boundary. Reject combinations of decoy and clean_stale. Keep labels private and record master and case seeds and generator version.

For Study 2 sample each (seed, probability, gap) case once and reuse its fares and truth at all six ratios. Round positive-probability fees to the nearest 1 DZD with a minimum of 1 DZD; remove the old 10 DZD floor. Retain the 20 DZD expected-loss eligibility threshold. The supplied all-eligible-pairs analysis found a worst ratio deviation of 50% with the 10 DZD floor (2.7% above 5%), versus 10% with the 1 DZD floor (0.8% above 5%). Record target and actual ratios, rounding deviations and exclusions. Do not reject separately by ratio. At zero probability retain the fixed 50 DZD fee.

Separate scripted choice generation from scoring. Missing or invalid choices under valid status become invalid_response. A boolean fault judgment under the originally reported valid status remains scorable independently of choice. Total cost and regret are undefined for failed attempts, which remain counted. Retain incurred fees. Report realized regret against the optimal policy on the same case and summarize by private strata.

The rule checker avoids the out-of-range fare when exactly one total is outside the range. If both are outside, it chooses the lower base plus taxes. Arithmetic correction and stale handling remain unchanged. Compare unprompted accuracy on harmful arithmetic tasks with a 50% random baseline, always trust at 0%, and prompted direct selection on the same tasks. Evidence of noticing requires accuracy clearly above the random baseline.

## Risks / Trade-offs
Balanced sampling changes the task distribution. Report conditional results and retain natural-frequency estimates separately. Bounded samplers must fail clearly with counts. Whole-dinar rounding can still change ratios, so record actual values and deviations.

## Migration Plan
Extend the local Python interfaces and tests after approval. Update both protocol languages and the roadmap during task 3.2. Preserve the archived change as historical context.

## Open Questions
Pilot sample sizes and provider settings remain deferred. The owner must approve implementation of this change.
