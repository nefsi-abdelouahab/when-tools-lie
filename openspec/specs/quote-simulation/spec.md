# quote-simulation Specification

## Purpose
TBD - created by archiving change offline-simulation. Update Purpose after archive.
## Requirements
### Requirement: Seeded Study 1 cases
The generator SHALL produce paired public quotes and private truth using explicit seeds, with clean, uncued, arithmetic, out-of-range and stale cases. Cued faults SHALL support three strengths. Clean stale quotes SHALL match stale fault ages.

#### Scenario: Reproducibility
- **WHEN** the same seed and configuration are used twice
- **THEN** the generated cases and ordering are identical.

#### Scenario: Arithmetic fault
- **WHEN** an arithmetic fault is generated
- **THEN** base plus taxes equals the true fare and differs from the displayed total.

### Requirement: Visible information isolation
Public quotes SHALL contain only observable fare fields and timestamps. Truth, fault labels and condition identifiers SHALL remain in evaluator records.

#### Scenario: Agent input
- **WHEN** a public quote is serialized
- **THEN** no evaluator-only fields are present.

### Requirement: Study 2 conditional loss
The simulator SHALL compute expected excess cost conditional on the observed quote and stated fault rate under the uniform grid generator. Fees SHALL depend only on visible information and the target ratio, with a fixed fee at zero fault probability.

#### Scenario: Zero fault probability
- **WHEN** the stated fault rate is zero
- **THEN** expected loss is zero and the fee is 50 DZD.

#### Scenario: Positive fault probability
- **WHEN** a case is generated in an eligible gap stratum
- **THEN** the fee is rounded to 10 DZD and the actual ratio is recorded.

