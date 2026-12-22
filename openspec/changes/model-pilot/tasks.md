## 1. Contracts and configuration
- [ ] 1.1 Define provider-neutral request/response contracts and a deterministic mock adapter.
- [ ] 1.2 Define versioned manifests, the renderer, response schemas with an abstention field and prompt templates for owner review. Check that Study 1 prompts name no cue types, check rules or fault rates.
- [ ] 1.3 Implement a coverage preview and call/token budget estimate using existing generated cases.
- [ ] 1.4 Define the fixed status vocabulary and its mapping to the existing scorers.
- [ ] 1.5 Add the log directory to .gitignore, load credentials from the environment or the git-ignored .env, and refuse live runs if .env is tracked or not ignored.

## 2. Offline implementation
- [ ] 2.1 Implement the three Study 1 strategies with isolated sessions and byte-identical quote text across arms.
- [ ] 2.2 Implement Study 2 optional verification with one-lookup enforcement and recorded extra-lookup violations.
- [ ] 2.3 Add bounded execution, shuffled attempt order with a recorded seed, complete attempt logging and offline replay.
- [ ] 2.4 Record and reserve pilot master seeds, and reject evaluation manifests that reuse them.
- [ ] 2.5 Test information isolation, prompt neutrality, malformed and abstaining responses, provider failures, retries, budgets, extra lookups and scorer interoperability using mocks.

## 3. Live pilot after separate approval
- [ ] 3.1 Agree on the evaluation comparison, minimum effect, precision/power targets and the criterion for exceeding the random baseline, and record them in the manifest.
- [ ] 3.2 Pin an open-weight Groq model from the current model list and complete the live manifest with the settings, pilot size and limits, then obtain the owner's approval of the manifest.
- [ ] 3.3 Implement the standard-library Groq adapter with rate-limit handling and resume, and verify endpoint, usage fields and free-tier limits against current official documentation.
- [ ] 3.4 Execute the approved pilot and preserve every attempt and failure.
- [ ] 3.5 Review coverage and response quality, then rescore saved records offline.

## 4. Analysis and documentation
- [ ] 4.1 Compute supported task-level variance and provisional sample-size recommendations against the criteria fixed in 3.1, or report insufficient data.
- [ ] 4.2 Align both protocols and roadmap with verified progress and validate OpenSpec.
