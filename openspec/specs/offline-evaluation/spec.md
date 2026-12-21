# offline-evaluation Specification

## Purpose
TBD - created by archiving change offline-simulation. Update Purpose after archive.
## Requirements
### Requirement: Scripted policies
The evaluator SHALL provide always-trust, rule-checker, never-verify, always-verify and optimal verification controls. The rule checker SHALL avoid the sole out-of-range total. If both totals are outside the range it SHALL choose the lower base plus taxes. Arithmetic faults SHALL use base plus taxes and stale flags SHALL leave the choice unchanged.

#### Scenario: Optimal verification
- **WHEN** expected loss exceeds the fee
- **THEN** the optimal policy verifies.

#### Scenario: One out-of-range total
- **WHEN** exactly one displayed total is outside the reference range
- **THEN** the rule checker flags it and chooses the other flight.

### Requirement: Scoring
The evaluator SHALL score explicit choices, valid judgments, false alarms, caution, fees and excess cost separately. Missing denominators SHALL be undefined and failures SHALL be counted. A missing or invalid choice with valid status SHALL be recorded as invalid_response. Boolean judgments under the originally reported valid status SHALL be scored independently of choice. Scripted decisions SHALL be generated separately. Failed attempts SHALL have undefined total cost and regret while retaining incurred fees. Regret SHALL compare realized total cost with the optimal policy on the same case. Summaries SHALL support private cue, strength, condition, harm and seed metadata and separate caution for clean and faulty stale cases.

#### Scenario: Harmless fault
- **WHEN** an incorrect quote preserves the cheapest flight
- **THEN** a correct choice and a fault flag are scored independently.

#### Scenario: Missing choice
- **WHEN** a response has valid status but no valid choice
- **THEN** success, total cost and regret are undefined and invalid_response is counted.

#### Scenario: Separate strata
- **WHEN** results include uncued and arithmetic faults
- **THEN** their detection rates are reported separately without exposing labels to agents.

#### Scenario: Judgment without choice
- **WHEN** the reported status is valid, the fault flag is boolean and the choice is missing
- **THEN** detection is scored, success is undefined and the invalid choice is counted.

### Requirement: Verification checks
The test suite SHALL cover reproducibility, isolation, exchangeable uncued ranking reversals and hand-scored cases.

#### Scenario: Uncued enumeration
- **WHEN** all distinct uniform triples are enumerated
- **THEN** exactly one third reverse the ranking.

### Requirement: Paired verification batches
Study 2 batches SHALL reuse each case across policies and fee ratios and record exclusions and realized costs.

#### Scenario: Verification comparison
- **WHEN** an optimal policy and another policy are scored on the same case
- **THEN** regret is the difference in their realized total costs for valid attempts.

