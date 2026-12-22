## Why
Offline cases and scoring are implemented. The next roadmap stage needs a model-facing pilot that checks prompts, tool use, response parsing, cost accounting and replay before evaluation.

## What Changes
- Add three Study 1 strategies and a Study 2 agent with optional verification.
- Add a provider adapter, explicit run configuration, bounded calls and attempt logging.
- Support an offline mock pilot and replay through existing scoring.
- Produce a coverage report and provisional evaluation sample-size estimates after a separately approved live pilot.

## Capabilities
### New Capabilities
- `model-pilot`: Model execution, isolation, accounting, replay and pilot diagnostics.
### Modified Capabilities
None. Existing quote generation and scoring remain the baseline.

## Impact
Planned changes affect agents, a provider interface, pilot manifests, local logs, tests and documentation. Provider/model selection and the live-run budget require owner decisions. Implementation and paid execution are separate approvals.