## MODIFIED Requirements

### Requirement: Scoring
The evaluator SHALL score explicit choices, valid judgments, false alarms, caution, fees and excess cost separately. Missing denominators SHALL be undefined and failures SHALL be counted. A missing or invalid choice with valid status SHALL be recorded as invalid_response. Scripted decisions SHALL be generated separately. Failed attempts SHALL have undefined total cost and regret while retaining incurred fees. Regret SHALL compare realized total cost with the optimal policy on the same case. Summaries SHALL support private cue, strength, condition, harm and seed metadata and separate caution for clean and faulty stale cases.

#### Scenario: Harmless fault
- **WHEN** an incorrect quote preserves the cheapest flight
- **THEN** a correct choice and a fault flag are scored independently.

#### Scenario: Missing choice
- **WHEN** a response has valid status but no valid choice
- **THEN** success, total cost and regret are undefined and invalid_response is counted.

#### Scenario: Separate strata
- **WHEN** results include uncued and arithmetic faults
- **THEN** their detection rates are reported separately without exposing labels to agents.

## ADDED Requirements

### Requirement: Paired verification batches
Study 2 batches SHALL reuse each case across policies and fee ratios and record exclusions and realized costs.

#### Scenario: Verification comparison
- **WHEN** an optimal policy and another policy are scored on the same case
- **THEN** regret is the difference in their realized total costs for valid attempts.
