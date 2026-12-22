## Context
The repository has reproducible generators, public inputs, scripted controls and scoring. The roadmap now calls for a model pilot. Existing cases are reused across strategies, with each model session isolated.

## Goals / Non-Goals
Check the complete model execution pipeline, coverage and replay. This change does not conduct final evaluation, add unreliable secondary sources or make research claims from pilot performance.

## Decisions
### Execution and approvals
Use a provider-neutral interface with a deterministic mock for offline tests and one real adapter. Default execution is offline. A live run requires explicit owner approval of a manifest containing provider, model/version, prompts, generation settings, retry policy, maximum calls, maximum tokens, timeouts and the confirmation that only a free-tier key is used.

**Provider.** Two free-tier providers are available in the owner's Agentic-ai project: Groq and Google Gemini. The pilot uses **Groq**, authenticated by the `GROQ_API_KEY` environment variable, with an **open-weight** instruction model. Open weights mean the model can be named exactly and rerun later by anyone, including on another host, while hosted preview models can change or be retired. The exact model is pinned in task 3.2 from Groq's current model list, preferring a large, widely documented open-weight model that supports JSON output. Gemini (`GOOGLE_API_KEY`) remains a possible second adapter in a later change, not in this one.

The Groq API is OpenAI-compatible, so the adapter is a single standard-library (`urllib`) client with no SDK dependency. At the owner's request the keys are copied into a `.env` file at the repository root. `.gitignore` excludes it, so it is never committed or pushed. The runner reads `GROQ_API_KEY` from the process environment first, then from `.env`, using a standard-library parser that accepts only `NAME=value` lines and ignores every other line. The model identifier returned by the API is recorded in every log record.

**Free tier only.** No billing is enabled and no money cap applies. The binding limits are calls, tokens and the provider's rate limits. Task 3.3 verifies the endpoint, request format, usage fields and the current free-tier rate limits for the pinned model against Groq's official documentation. The runner respects rate-limit responses: it waits as the response directs, or stops with status budget_stop. A rate-limited request is never counted as a retry of the model's answer.

**Key pool (owner's decision, 22 Dec 2026).** The owner supplies several Groq keys (`GROQ_API_KEY` and `GROQ_API_KEY_1..n`, all in the git-ignored `.env`). The adapter uses them round robin. A rate-limited key cools for its `retry-after` and the same request goes to the next available key; the runner waits or stops only when every key is cooling. Every key reaches the same model on the same host with the same settings, so rotation changes no experimental condition. Each call records the 1-based key index, never the key, and the number of rate-limited hops, so any per-key difference can be checked afterwards.

**Multi-day runs.** Free-tier daily token limits may not cover the pilot in one day. The runner can therefore resume from its logs. It never repeats an attempt that already has a record, and it records each session's start and end time. The shuffled attempt order keeps day-to-day drift from lining up with a strategy or cell.

**Proposed live settings** (recorded in the manifest, approved with it):
- temperature 0 and a requested seed, recorded even where the provider ignores them;
- zero retries; 60-second timeout per call;
- hard limits of 1,200 calls and 2,500,000 total tokens, with execution stopping before any request that could exceed them. The token ceiling covers the conservative worst case of a 1,024-token output cap, which leaves room for reasoning tokens. Expected use is about 0.5M tokens.

**Pinned model and verified limits (task 3.2–3.3, 22 December 2026).**
- **Model.** The model is `openai/gpt-oss-120b`, an open-weight model listed as production on Groq. It is the only large production open-weight model available to the key; the other candidates are preview models.
- **Output and reasoning.** Strict `json_schema` output is used, with `reasoning_effort` set to `low` and `include_reasoning` false. The model reasons internally before answering, so the direct arm is the model's first visible answer, not reasoning-free. Self-reflection adds a second, explicit review call on top of that.
- **Probe call.** One call outside the study cases confirmed the parameters. It also confirmed the free-tier limits: 100 requests per day and 8,000 tokens per minute.
- **Run pacing.** Calls are spaced 6.5 seconds apart for the 10-requests-per-minute limit. The runner stops before starting an attempt that the remaining daily allowance cannot finish, so day boundaries never cut an attempt. At about 830 calls the pilot needs roughly nine daily sessions, each resumed with the same command.

### Strategies
Study 1 prompted direct selection returns choice, boolean fault judgment and optional suspected flight. Self-reflection makes a provisional call followed by one review call with the same public quote and provisional response. Unprompted selection requests choice only and does not mention faults. Persist both self-reflection responses and score the final one. Missing fields are preserved as missing, never filled from hidden truth. The extra call is part of self-reflection's cost. If the provisional call fails at transport level, the attempt fails and no review call is made. If the provisional response is malformed, the review call still runs on its raw text, and the provisional status is recorded.

Study 1 prompts do not name cue types, check rules (arithmetic, range or validity), the fault rate or the share of clean tasks. Prompted arms ask only whether the quote contains a fault. The study measures whether an agent applies such checks unprompted, so naming them would answer the research question in the prompt.

Study 2 provides the disclosed fault model and fee. Allow zero or one verification lookup per task. The harness supplies the second source's fares only after a valid lookup request and records its fee even if the final answer fails. A further lookup request receives a fixed refusal without new information and without a further fee. It is recorded as an extra-lookup violation, and the attempt continues to its final answer, which is scored normally. The simulated DZD fee is part of the task and is unrelated to provider usage.

### Rendering
A versioned renderer turns public fields into prompt text as a pure function. Flights are labelled A and B in generator order. Amounts are written in DZD. Quote and validity times are rendered as minutes, with the quote age relative to now; this unit is a proposal for owner review in task 1.2. Within a case, all three Study 1 arms receive byte-identical quote text and differ only in their instructions. The renderer version is part of the manifest.

### Response schema and statuses
Responses use a versioned structured schema with an explicit abstention field, so that abstaining is distinct from a malformed response. The runner uses one fixed vocabulary: valid, invalid_response, abstention, provider_error, timeout and budget_stop. Every non-valid status is passed to the existing scorers unchanged and counted as a failure. Tool events and extra-lookup violations are recorded beside the status, not in place of it.

### Isolation and reproducibility
Generate cases once into an evaluator-only manifest. Only explicit public input fields enter prompts. No case ids, seeds, cue labels, signs, sides, true prices or condition metadata enter model context. Each case-strategy run starts a fresh session, including clean/fault partners and the six fee variants. Reflection retains only its own provisional response. Record requested seeds and unsupported provider settings without claiming deterministic model output.

Pilot master seeds are recorded in the manifest and reserved. Evaluation must use a disjoint master-seed set, and the manifest tooling rejects an evaluation manifest that reuses a pilot seed. The order of attempts across cases, arms and studies is shuffled with a recorded seed and interleaved, so provider drift over time does not line up with a strategy or cell.

### Coverage
Build an offline coverage matrix over cue, strength, harm and range side, plus plain, edge, near-expiry and stale clean controls. Mark infeasible cells explicitly. Cover all three Study 1 arms. For Study 2 cover zero-error controls and positive-rate cells across both gaps and all six ratios. Use a configurable per-cell count. Preview the total calls and token envelope before requesting live approval.

**Proposed pilot size.** Three cases per cell.
- Study 1 has 24 feasible fault cells (cue × strength × harm × side). With their clean controls that is 72 pairs, or 144 cases. Add three cases each for the edge and near-expiry decoys, so the decoys are covered directly rather than only through the 80/10/10 mix. That gives 150 cases.
- Each Study 1 case costs four calls: direct 1, self-reflection 2 and unprompted 1. That is 600 calls.
- Study 2 has 38 cells: 2 zero-error cells and 36 positive-rate cells. That gives 114 tasks at up to two calls each, so at most 228 calls.
- The planned total is about 830 calls, inside the 1,200-call limit. The coverage preview in task 1.3 must confirm these counts before approval.

### Accounting and replay
Store manifest identity, public requests, raw responses, parsed fields, timestamps, latency, model settings, tool events, tokens when available, retry attempts and failure statuses in local JSONL logs under a directory listed in .gitignore. Credentials are read from the environment or the git-ignored `.env`, and never written into manifests, prompts, logs, test fixtures or error messages. Proposed retry default is zero, with any approved retry cap recorded and all retries charged to budgets. Preserve transport errors, invalid responses, abstentions and budget stops. Never silently discard attempts. Replay maps records back to private cases and existing scorers without network access.

### Prompts and verification exchange
Prompts are written in English, the primary protocol language. The verification lookup is a two-turn structured exchange, not native tool calling. The agent answers with a structured response that either requests the lookup or gives a final choice. The harness then replies with the second source's fares and asks for the final choice. This keeps the strategy contract identical if another provider is added later.

### Pre-specified analysis criteria (proposed)
- **Unprompted arm.** Evidence of noticing requires the lower bound of the two-sided 95% Wilson interval for correct choice on harmful arithmetic tasks to exceed 0.5.
- **Paired arm comparisons.** The smallest effect of interest is 10 percentage points in detection between strategies on the same tasks.
- **Sizing.** Evaluation sample sizes target 80% power at α = 0.05, two-sided.
- **Study 2.** The primary comparison is mean regret against the optimal policy, with a smallest effect of interest of 20 DZD.

These criteria are recorded in the manifest before the live run, and changing them requires a new manifest revision.

### Pilot report
Report coverage, counts, response validity, usage and failures separately from scripted controls. Estimate paired task-level variance for prospective evaluation sizing, keeping repeated decisions together. The evaluation comparison, smallest effect of interest, target precision/power and the criterion for unprompted accuracy "clearly above" the 50% random baseline must be fixed before the live pilot runs, not after its results are seen. Report insufficient pilot information explicitly. The pilot checks feasibility and is not an estimate of final research effects.

## Risks / Trade-offs
Provider token accounting and deterministic settings vary. Record unavailable values explicitly and use conservative request limits when enforcing budgets. Pilot variance can be unstable, so report uncertainty and assumptions. Prompt changes require a new manifest revision and fresh evaluation seeds later.

## Migration Plan
Implement mock execution, adapters, strategy contracts and replay tests after owner review. Review the coverage preview and concrete provider settings before live execution. Update both protocols and roadmap only to reflect verified progress.

## Open Questions
The provider, model, credential source, prompt language, verification mechanism, pilot size, limits and analysis criteria are decided above. Still open:
- Final prompt wording, and the renderer's time unit and wording. These are reviewed in task 1.2.
- The exact Groq model, pinned in task 3.2, and its free-tier limits, verified in task 3.3.
Live execution also still requires the owner's separate approval of the completed manifest.