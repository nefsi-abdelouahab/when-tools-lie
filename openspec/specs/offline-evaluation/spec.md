# offline-evaluation Specification

## Purpose
TBD - created by archiving change offline-simulation. Update Purpose after archive.
## Requirements
### Requirement: Scripted policies
The evaluator SHALL provide always-trust, rule-checker, never-verify, always-verify and optimal verification controls.

#### Scenario: Optimal verification
- **WHEN** expected loss exceeds the fee
- **THEN** the optimal policy verifies.

### Requirement: Scoring
The evaluator SHALL score choices, valid judgments, false alarms, caution, fees and excess cost separately. Missing denominators SHALL be undefined and failures SHALL be counted.

#### Scenario: Harmless fault
- **WHEN** an incorrect quote preserves the cheapest flight
- **THEN** a correct choice and a fault flag are scored independently.

### Requirement: Verification checks
The test suite SHALL cover reproducibility, isolation, exchangeable uncued ranking reversals and hand-scored cases.

#### Scenario: Uncued enumeration
- **WHEN** all distinct uniform triples are enumerated
- **THEN** exactly one third reverse the ranking.

