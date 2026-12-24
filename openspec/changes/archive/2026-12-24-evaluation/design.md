## Context
The pilot (`pilot-1`, 22 December 2026) ran 564 attempts with `openai/gpt-oss-120b` on Groq's free tier. Every attempt is accounted for and can be rescored offline. Its report fixes three things for the evaluation:

- **Sizing.** The reflection − direct detection comparison needs about 114 non-stale fault cases, which is `per_cell` 7.
- **Unprompted criterion.** It was clearly not met (0/9).
- **Study 2 outcome.** Mean regret is too heavy-tailed to size. The owner therefore chose agreement with the optimal verification decision as the Study 2 primary outcome.

The harness already provides the components the evaluation reuses:

- the key-pool adapter and the runner, with pacing, budgets, resume and the daily-limit stop;
- the reserved-seed check;
- offline replay and the `analyze` command.

About 5 % of pilot attempts were lost to transport failures, mostly a local network outage. Under zero retries those attempts were never repeated.

## Goals / Non-Goals

**Goals:**
- Run the frozen protocol on fresh, reserved seeds. The model, prompts, renderer and settings are unchanged from the pilot.
- Pre-register every evaluation comparison in the manifest before the first live call.
- Keep avoidable attrition low without ever retrying a model reply.
- Produce paired estimates with resampled intervals, plus breakdowns by cue, strength, harm and loss-to-fee ratio.
- Regenerate an evaluation report offline from the log.

**Non-Goals:**
- The Study 2 repeat with an unreliable second source and shared errors. It stays on the roadmap as its own change.
- Other models, providers or prompt revisions.
- Figures, the public write-up and the LinkedIn draft (roadmap stage 4).
- Re-analysing or changing the pilot.

## Decisions

### Frozen protocol, new manifest revision
The evaluation manifest `experiments/eval-1/manifest.json` sets `manifest_version` to "2". It keeps the pilot's values unchanged:

| Kept from the pilot | Value |
|---|---|
| Model | `openai/gpt-oss-120b` |
| Provider options | `reasoning_effort` low, `include_reasoning` false |
| Generation settings | temperature 0, seed 20261222, `max_output_tokens` 1024 |
| Prompt and renderer | version 1 |
| Pacing | `min_interval_s` 6.5 |

What changes:

- **Seeds.** New master seeds (8101, 8102, 8103) are reserved under `eval-1` in `experiments/reserved-seeds.json`. The existing check rejects any overlap with the pilot.
- **Sample size.** `per_cell` 7 gives 350 Study 1 cases × 3 arms and 266 Study 2 tasks.
- **Limits.** `max_calls` 3,000 and `max_tokens` 6,000,000. The preview gives 1,666–2,198 calls; the margin covers transport retries. Its conservative token estimate, which assumes every reply uses the full output cap, is 5.29 million. The pilot averaged about 590 tokens a call, which suggests about 1.3 million in practice. On the free tier the token limit is a safety cap, not a cost.

Changing the protocol would make the pilot's variance and the evaluation incomparable. That is why prompt version 2 and a different model are both rejected.

### Pre-registered analysis criteria
Version 2 manifests require extra analysis keys, so an incomplete evaluation manifest cannot be approved. Version 1 (`pilot-1`) keeps its own keys and replays unchanged. The criteria are:

- **Study 1, primary.** The paired reflection − direct difference in detection on non-stale fault cases. The smallest effect is 10 pp, with α 0.05 two-sided and power 0.8.
- **Study 1, unprompted.** The 95 % Wilson lower bound for correct choice on harmful arithmetic faults must exceed 0.5. The pilot already makes failure likely. The evaluation reports the criterion on 21 tasks rather than dropping it.
- **Study 2, primary.** The share of tasks where the agent's verify decision equals the optimal policy's decision. It is compared, paired by task, with the never-verify policy. Never-verify is the constant policy with the higher agreement in the pilot, and it is fixed here before any evaluation data are seen. The smallest effect is 10 pp.
- **Study 2, secondary.** Mean regret and total cost against the scripted policies, by loss-to-fee ratio.
- **Bootstrap.** The seed (`analysis.bootstrap_seed`) and the number of resamples (2,000) are recorded.

Other Study 2 comparators were considered and rejected:
- Agreement against 0.5: it ignores that optimal verification is not balanced on the realised tasks.
- Agreement against the better constant policy chosen on evaluation data: that choice would be made after seeing the data.

### Transport retries only
Version 2 manifests can set `retries` greater than 0 and `retry_wait_s`.

- A retry applies only to transport failures: timeouts, connection and DNS errors, and HTTP 5xx.
- It never applies to HTTP 4xx (429 has its own handling), to a schema rejection, or to any reply the model produced.
- The runner waits `retry_wait_s` before each retry. Every try is charged to the budget and logged with its retry index.
- The evaluation sets `retries` 3 and `retry_wait_s` 30. This would have covered the pilot's short network outage.

### Model consistency guard
With `require_model_match` set, any reply whose returned model id differs from the manifest's model stops the run, and the stop is recorded. That attempt is kept as `budget_stop` with the returned id, so a provider-side model change cannot silently mix two models into one run.

### Resampled paired analysis
`analyze` gains a percentile cluster bootstrap that uses only the standard library:

- **Study 1 resampling unit:** the clean/fault pair (cell and pair index). The pair carries every arm's decision on both cases.
- **Study 2 resampling unit:** the draw. A draw carries its fee-ratio variants.

Normal-approximation sizes stay, for comparison with the pilot.

New tables, each with model and scripted rows on the same valid tasks:

- **Study 1:** success, detection, false alarms, caution and localisation by cue × strength × harm, for each arm.
- **Study 2:** verify rate, agreement, regret and total cost by loss-to-fee ratio, with never, always and optimal alongside.

### Report and documentation
`experiments/eval-1/report.md` follows the pilot report's structure: coverage, quality, results, pre-registered comparisons and limitations. Every figure in it comes from `analyze`. The roadmap's stage-3 items and both protocols are updated only with verified results.

## Risks / Trade-offs

| Risk | Mitigation |
|---|---|
| The free-tier pool shrinks or a key is revoked mid-run | Rejected keys are dropped. The daily-limit stop and resume continue the run on later days with no repeats. |
| The provider updates the model behind the same name | The model consistency guard stops the run. Prompts, settings and seeds are recorded, so a re-run is possible. |
| The Study 2 agreement comparison is underpowered once draws are clustered | The report gives the interval and makes no claim of an effect the data cannot support. The pilot suggests 180–240 tasks; the plan has 266. |
| Retries could hide a systematic provider problem | Every retry is logged and counted. The report gives first-try failure rates by arm. |
| The unprompted criterion is effectively predetermined by the pilot | It stays pre-registered and is reported on a larger sample. Its interpretation is stated as confirmation, not discovery. |
| Several sessions over several days | The shuffled order prevents day effects from lining up with arms or cells. Session boundaries are recorded. |

## Migration Plan
1. Implement the version 2 manifest fields, the retry wait, the model guard and the analysis extensions, behind offline tests. `pilot-1` must replay and analyse exactly as before.
2. Draft `eval-1`, preview it, and get the owner's approval. Only then reserve its seeds.
3. Run live, resuming daily until no attempts remain.
4. Rescore offline, write the report and update the documentation.

There is nothing to roll back: the pilot artefacts are not changed.

## Open Questions
- Owner approval of the `eval-1` manifest, including the Study 2 comparison against never-verify.
- Whether the unreliable-second-source repeat follows as a separate change.
