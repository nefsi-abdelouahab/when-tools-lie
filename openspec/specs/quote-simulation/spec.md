# quote-simulation Specification

## Purpose
TBD - created by archiving change offline-simulation. Update Purpose after archive.
## Requirements
### Requirement: Seeded Study 1 cases
The generator SHALL produce paired public quotes and private truth using explicit seeds, with clean, uncued, arithmetic, out-of-range and stale cases. Cued faults SHALL support three strengths. Arithmetic totals SHALL stay inside the reference range while preserving mismatch magnitude. When both signs are feasible the seeded generator SHALL choose the sign and record it privately; when neither is feasible it SHALL fail clearly. Range faults SHALL cover feasible sides and require displayed total minus taxes to be strictly positive. Clean stale quotes SHALL match stale fault ages and positions, with clean fares drawn independently of the harm request. The generator SHALL use a per-case attempt budget, report aggregate counts and identify the cell on failure. Mixed batches SHALL cover 12 cells including both feasible range sides and report the unavailable below-range strength-3 cell. The generator SHALL support bounded harm-stratified sampling, exclude visible ties from harm strata and report ties and exclusions separately. Clean plain, edge and near-expiry conditions SHALL be labeled privately, with 80%, 10% and 10% shares among non-stale clean cases. Edge means within 300 DZD inclusive. Combining decoy and clean_stale SHALL be rejected.

#### Scenario: Reproducibility
- **WHEN** the same seed and configuration are used twice
- **THEN** the generated cases and ordering are identical.

#### Scenario: Arithmetic fault
- **WHEN** an arithmetic fault is generated
- **THEN** base plus taxes equals the true fare and differs from the displayed total, which remains in range.

#### Scenario: Both signs feasible
- **WHEN** both mismatch signs keep the total in range
- **THEN** the seeded generator draws and privately records the sign.

#### Scenario: Harmful stratum
- **WHEN** a harmful stratum is requested
- **THEN** clean true fares are sampled independently of that request and tied visible totals are reported separately.

#### Scenario: Lower range bound
- **WHEN** a lower-range cell would make total minus taxes nonpositive
- **THEN** the generator reports the cell as unavailable.

#### Scenario: Conflicting clean conditions
- **WHEN** decoy and clean_stale are requested together
- **THEN** the generator rejects the combination.

#### Scenario: Mixed-side batch
- **WHEN** a default mixed batch is generated over a complete cycle
- **THEN** both range sides are present and the unavailable below-range strength-3 cell is recorded.

#### Scenario: Per-case attempt budget
- **WHEN** a case or pair is accepted and another is requested
- **THEN** its attempt budget resets while batch counts remain cumulative.

### Requirement: Visible information isolation
Public quotes SHALL contain only observable fare fields and timestamps. Truth, fault labels, condition identifiers, signs, sides, seeds and sampling metadata SHALL remain in evaluator records.

#### Scenario: Agent input
- **WHEN** a public quote is serialized
- **THEN** no evaluator-only fields are present.

### Requirement: Study 2 conditional loss
The simulator SHALL compute expected excess cost conditional on the observed quote and stated fault rate under the uniform grid generator. Fees SHALL depend only on visible information and the target ratio, with a fixed fee at zero fault probability. Positive-probability cases SHALL require expected loss of at least 20 DZD and round fees to the nearest whole dinar with a minimum of 1 DZD. The old 10 DZD floor SHALL be removed. All six ratios for a case SHALL share fares and truth. Target and actual ratios and exclusion counts SHALL be recorded.

#### Scenario: Zero fault probability
- **WHEN** the stated fault rate is zero
- **THEN** expected loss is zero and the fee is 50 DZD.

#### Scenario: Positive fault probability
- **WHEN** a case is generated in an eligible gap stratum
- **THEN** the fee is rounded to 1 DZD with a minimum of 1 DZD and the actual ratio is recorded.

#### Scenario: Six ratios
- **WHEN** one case is generated at all six ratios
- **THEN** fares and truth are identical and only the fee differs.

#### Scenario: Fee below the old floor
- **WHEN** the fee computed from the target ratio is below 10 DZD
- **THEN** the fee is not raised to 10 DZD and the actual ratio is recorded.

