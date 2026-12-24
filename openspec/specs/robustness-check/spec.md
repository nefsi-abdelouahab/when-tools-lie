# robustness-check Specification

## Purpose
TBD - created by archiving change robustness-1. Update Purpose after archive.
## Requirements
### Requirement: Scoped manifests sharing a seed group
The tooling SHALL accept a version 3 manifest with a `scope` (Study 1 cues, Study 1 arms, a case count per study, decoys on or off) and a `seed_group`. Manifests in one seed group SHALL be allowed to share seeds with each other, and with no other manifest. A version 1 or 2 manifest SHALL keep its plan and identity, and SHALL be rejected if it sets a version 3 field.

#### Scenario: Group members share seeds
- **WHEN** three version 3 manifests with `seed_group` `robustness-1` use the same seeds, and the group has reserved them
- **THEN** the seed check accepts each of them, and rejects any manifest outside the group that uses those seeds

#### Scenario: Earlier manifests unchanged
- **WHEN** the pilot-1 and eval-1 manifests are loaded
- **THEN** their plans and identities equal those recorded in their logs

### Requirement: Scope selects cases without moving them
A scoped plan SHALL contain only the cells, arms and decoys in its scope. A cell in scope SHALL contain the same cases as in an unscoped plan with the same seeds and case count.

#### Scenario: Arithmetic-only plan
- **WHEN** the scope lists cue `arithmetic`, arms `unprompted` and `direct`, `study1_per_cell` 8 and no decoys
- **THEN** the plan has 96 Study 1 cases in those two arms only, and no decoy or other-cue case

### Requirement: Cross-run paired comparison
The analysis SHALL compare a treatment run with a control run that share a seed group, pairing items by case key and using only items valid in both runs. For each pair of runs it SHALL report:

- Study 1: the difference in correct choice on harmful arithmetic faults in the `unprompted` arm, resampled over clean/fault pair units;
- Study 2: the difference in fee sensitivity (verify rate at ratios above 1 minus below 1), resampled over draws.

Each estimate SHALL carry a 95 % percentile interval and a two-sided bootstrap p-value. Holm SHALL be applied across the pre-registered primary tests. Where data are insufficient it SHALL say so.

#### Scenario: Holm decision
- **WHEN** four primary tests have bootstrap p-values
- **THEN** each test reports its Holm-adjusted decision at the manifest's alpha, and its criterion is met only if that decision rejects and the estimate reaches the smallest effect

#### Scenario: Different seed groups
- **WHEN** the control and treatment manifests do not share a seed group
- **THEN** the comparison is refused

### Requirement: Robustness live gating and report
Each version 3 manifest SHALL list the pre-registered comparisons, the smallest effect, the multiplicity rule, the control manifest and the bootstrap settings before a live run. It SHALL need owner approval. The report SHALL give coverage, quality, each setting's measures, the cross-run comparisons and the limitations, including whether each model used reasoning tokens.

#### Scenario: Missing pre-registration
- **WHEN** a version 3 manifest without its control or multiplicity rule is checked for a live run
- **THEN** the live check lists the missing items

