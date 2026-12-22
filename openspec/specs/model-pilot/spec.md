# model-pilot Specification

## Purpose
TBD - created by archiving change model-pilot. Update Purpose after archive.
## Requirements
### Requirement: Explicit run configuration
The runner SHALL default to offline mock mode. Live execution SHALL require an explicitly approved complete run manifest with provider, model, prompts, settings, budgets and retry limits.

#### Scenario: Incomplete live configuration
- **WHEN** live settings or approval are missing
- **THEN** no provider request is made and the missing inputs are reported.

#### Scenario: Missing credential
- **WHEN** a live run is requested and GROQ_API_KEY is set neither in the environment nor in the git-ignored .env file
- **THEN** no provider request is made and the missing variable is reported by name only.

### Requirement: Groq adapter
The live adapter SHALL call the Groq OpenAI-compatible API on the free tier, with the open-weight model named in the approved manifest, using only the Python standard library. It SHALL record the model identifier returned by the API, token usage when reported and latency for every call. It SHALL stop before any request that could exceed the approved call or token limits. It SHALL honour rate-limit responses without counting them as model retries, and the runner SHALL resume from its logs without repeating recorded attempts.

#### Scenario: Usage not reported
- **WHEN** a response does not report token usage
- **THEN** usage is recorded as unavailable and the budget check uses the conservative request limit.

#### Scenario: Rate limit
- **WHEN** the provider returns a rate-limit response
- **THEN** the runner waits as directed or stops with budget_stop, and no model answer is fabricated or repeated.

#### Scenario: Resume
- **WHEN** a stopped run is resumed
- **THEN** attempts that already have log records are skipped and the remaining attempts continue in the recorded shuffled order.

### Requirement: Strategy contracts
The runner SHALL implement prompted direct selection, two-call self-reflection and unprompted choice-only selection. Study 2 SHALL support at most one optional verification lookup. Missing output fields SHALL not be synthesized.

#### Scenario: Reflection
- **WHEN** self-reflection runs
- **THEN** both calls are recorded and the final response is scored using the original public quote.

#### Scenario: Verification
- **WHEN** a valid verification request is made
- **THEN** only the secondary fares are returned, the fee is recorded and subsequent lookup requests are rejected.

#### Scenario: Extra lookup
- **WHEN** a second lookup is requested in the same attempt
- **THEN** a fixed refusal without new information is returned, no further fee is charged, the violation is recorded and the final answer is scored normally.

#### Scenario: Malformed provisional response
- **WHEN** the first self-reflection response is malformed but the call succeeded
- **THEN** the review call runs on the raw provisional text and the provisional status is recorded.

### Requirement: Neutral prompts
Study 1 prompts SHALL NOT name cue types, check rules, the fault rate or the share of clean tasks. Prompted arms SHALL ask only whether the quote contains a fault. Unprompted prompts SHALL not mention faults.

#### Scenario: Prompt review
- **WHEN** a Study 1 prompt template is checked
- **THEN** it contains no reference to arithmetic consistency, the reference range as a check, quote validity as a check, or fault prevalence.

### Requirement: Deterministic rendering
Prompt text SHALL be produced by a versioned pure function of public fields. Within a case, all Study 1 arms SHALL receive identical quote text and differ only in instructions.

#### Scenario: Identical quotes across arms
- **WHEN** one case is rendered for the three Study 1 arms
- **THEN** the quote portion of each prompt is byte-identical.

### Requirement: Status vocabulary
The runner SHALL record each attempt with exactly one status: valid, invalid_response, abstention, provider_error, timeout or budget_stop. The response schema SHALL include an explicit abstention field. Non-valid statuses SHALL be passed to the existing scorers unchanged and counted as failures.

#### Scenario: Abstention
- **WHEN** a response sets the abstention field
- **THEN** the attempt is recorded as abstention, not as invalid_response.

### Requirement: Reserved pilot seeds and run order
Pilot master seeds SHALL be recorded and reserved. Evaluation manifests reusing a pilot seed SHALL be rejected. Attempt order SHALL be shuffled with a recorded seed, interleaving cases, arms and studies.

#### Scenario: Seed reuse
- **WHEN** an evaluation manifest includes a pilot master seed
- **THEN** the manifest is rejected and the overlapping seeds are reported.

### Requirement: Isolated inputs
Each case-strategy attempt SHALL start an isolated session. Public requests SHALL exclude evaluator metadata and hidden truth except for the authorized secondary-tool reply.

#### Scenario: Related cases
- **WHEN** clean/fault partners or fee variants are evaluated
- **THEN** their conversations do not share history.

### Requirement: Complete accounting and replay
All attempts, tool calls, failures and retries SHALL be logged locally with available usage, in a directory excluded from Git. Failed attempts SHALL remain in denominators. Credentials SHALL be read from the environment or from a git-ignored .env file at the repository root, and SHALL NOT appear in manifests, prompts, logs, test fixtures or error messages. The runner SHALL refuse a live run if .env is not ignored by Git. Replay SHALL require no network calls and SHALL use existing scoring rules.

#### Scenario: Missing choice
- **WHEN** a response lacks a choice but includes a valid boolean judgment
- **THEN** the judgment remains scorable, the choice is invalid and the attempt is retained.

#### Scenario: Budget stop
- **WHEN** the next request would exceed an approved limit
- **THEN** execution stops and records the affected attempts and incurred usage.

### Requirement: Pilot coverage and interpretation
The pilot SHALL report coverage for all three Study 1 arms and Study 2 conditions, mark unavailable cells and distinguish scripted from model results. Sample-size recommendations SHALL state their comparison, assumptions and data sufficiency. The comparison, smallest effect of interest, precision/power targets and the criterion for exceeding the random baseline SHALL be recorded before the live pilot runs.

#### Scenario: Criteria fixed in advance
- **WHEN** a live pilot run is requested
- **THEN** it is refused unless the analysis criteria are already recorded in the manifest.

#### Scenario: Insufficient variance information
- **WHEN** the pilot cannot support a variance estimate for the chosen comparison
- **THEN** the report states that no supported sample-size recommendation is available.

