## Why
The two studies need reproducible synthetic cases and independently testable scoring before any model calls can be trusted.

## What Changes
- Generate seeded Study 1 quotes with controlled cues and matched clean cases.
- Enumerate Study 2 conditional expected loss and derive verification fees.
- Add scripted controls, isolated scoring and offline tests.

## Capabilities

### New Capabilities
- `quote-simulation`: Reproducible synthetic quote generation for both studies.
- `offline-evaluation`: Scripted policies and scoring of decisions and verification costs.

### Modified Capabilities
None.

## Impact
Adds a standard-library Python package and unittest suite under src and tests. No provider calls, paid services or real bookings.
