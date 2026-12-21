## Why
The independent review found overlapping cues, incomplete case metadata and silent substitution of missing decisions. These can bias the pilot and invalidate comparisons.

## What Changes
- Isolate arithmetic cues and generate labeled clean decoys and matched stale controls.
- Support harm-stratified sampling with explicit tie handling and report sampling exclusions.
- Require explicit model choices in scoring and expose separate scripted decisions.
- Round verification fees to whole dinars, preserve paired cases across ratios and report actual ratios and regret.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `quote-simulation`: Refine cue generation, clean controls, sampling metadata and verification fees.
- `offline-evaluation`: Require explicit choices, failure accounting, regret and stratum reporting.

## Impact
Changes the synthetic generators, evaluator, tests and protocol documentation after approval. No model calls, paid runs or real bookings are included.
