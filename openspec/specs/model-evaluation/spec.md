# model-evaluation Specification

## Purpose
TBD - created by archiving change evaluation. Update Purpose after archive.
## Requirements
### Requirement: Frozen evaluation manifest
The evaluation SHALL run from a version 2 manifest. It SHALL use the same provider, model, provider options, generation settings, prompt version and renderer version as the approved pilot. Its master seeds SHALL be reserved under the evaluation's name and SHALL be disjoint from every seed reserved before. The manifest SHALL be approved by the owner before seeds are reserved and before any live call.

#### Scenario: Seed reuse
- **WHEN** an evaluation manifest uses a master seed already reserved by another run
- **THEN** the run is refused and no provider request is made.

#### Scenario: Protocol drift
- **WHEN** the evaluation manifest's prompt or renderer version does not match the code
- **THEN** the live run is refused and the mismatch is reported.

### Requirement: Pre-registered evaluation criteria
A version 2 manifest SHALL NOT pass the live check unless its analysis section records each of:

- the Study 1 primary paired comparison, with its smallest effect;
- the unprompted criterion;
- the Study 2 primary outcome, agreement with the optimal verification decision, and its paired comparator;
- the Study 2 smallest effect in percentage points;
- the secondary regret effect in DZD;
- power and alpha;
- the bootstrap seed and the number of resamples.

Version 1 manifests SHALL keep their original requirements.

#### Scenario: Missing criterion
- **WHEN** a version 2 manifest lacks any pre-registered analysis key
- **THEN** the live run is refused and the missing keys are named.

#### Scenario: Pilot unchanged
- **WHEN** the pilot-1 manifest and log are replayed and analysed
- **THEN** they produce the same statuses and pre-specified results as before this change.

### Requirement: Transport-only retries
When a manifest sets a retry limit above zero, the runner SHALL retry a call only after a transport failure: a timeout, a connection or name-resolution error, or an HTTP 5xx response. It SHALL wait the manifest's `retry_wait_s` before each retry. It SHALL NOT retry an HTTP 4xx response, a schema rejection or any reply produced by the model. Every try SHALL be charged to the budget and logged with its retry index.

#### Scenario: Network outage
- **WHEN** a call times out and retries remain
- **THEN** the runner waits retry_wait_s, sends the same request again and records both tries.

#### Scenario: Model reply not retried
- **WHEN** a call returns a reply that parses as invalid_response, or a request is rejected with HTTP 400
- **THEN** no retry is made and the attempt keeps that outcome.

### Requirement: Model consistency
When a manifest sets `require_model_match`, the runner SHALL compare every returned model identifier with the manifest's model. On a mismatch it SHALL stop the run, record a stop event naming the returned identifier and keep the attempt as budget_stop.

#### Scenario: Provider serves a different model
- **WHEN** a reply reports a model identifier other than the manifest's model
- **THEN** the run stops and no further attempt is started.

### Requirement: Resampled paired analysis
The offline analysis SHALL estimate each paired comparison with a percentile cluster bootstrap, using the manifest's bootstrap seed and number of resamples. Study 1 SHALL resample whole clean/fault pairs, each with every arm's decisions on both cases. Study 2 SHALL resample whole draws, each with all its fee-ratio variants. Results SHALL be reproducible from the log and the manifest without network access.

#### Scenario: Reproducible interval
- **WHEN** the analysis runs twice on the same log and manifest
- **THEN** the point estimates and intervals are identical.

#### Scenario: Repeated decisions kept together
- **WHEN** a bootstrap resample includes a pair or a draw
- **THEN** every decision belonging to it is included together.

### Requirement: Evaluation breakdowns and report
The analysis SHALL report:

- for Study 1: success, detection, false alarms, caution and localisation by cue, strength and harm for each arm;
- for Study 2: verify rate, agreement, regret and total cost by loss-to-fee ratio.

It SHALL give the scripted policies on the same valid tasks alongside the model. It SHALL give first-try failure rates and retries by arm. It SHALL state each pre-registered comparison's estimate, interval and whether its criterion was met. Where data are insufficient for a comparison, it SHALL say so.

#### Scenario: Insufficient data
- **WHEN** a comparison has fewer than two resampling units or no variation
- **THEN** the report states that no supported estimate is available instead of reporting one.

