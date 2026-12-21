## Why
The independent review found overlapping cues, incomplete case metadata and silent substitution of missing decisions. These can bias the pilot and invalidate comparisons.

## What Changes
- Isolate arithmetic cues and generate labeled clean decoys and matched stale controls.
- Support harm-stratified sampling with explicit tie handling and report sampling exclusions.
- Require explicit model choices in scoring and expose separate scripted decisions.
- Record realized fee ratios, condition metadata and per-stratum metrics; add batch generation and regression tests.

## Capabilities

### New Capabilities
- `simulation-validity`: Validity safeguards and scoring requirements extending the active offline-simulation change.

### Modified Capabilities
None in the archived specification set. This change supplements the unarchived offline-simulation artifacts.

## Impact
Changes the synthetic generators, evaluator, tests and protocol documentation. No model calls, paid runs or real bookings.
