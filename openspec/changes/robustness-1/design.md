## Context
Evaluation 1 used `openai/gpt-oss-120b` at `reasoning_effort` low on the Groq free tier. Groq currently serves our keys two other chat models with strict JSON schema output and reasoning controls: `openai/gpt-oss-20b` (smaller) and `qwen/qwen3.8-27b` (another family). One probe call on 24 December 2026 confirmed that Qwen accepts the study's request parameters, returns schema-valid output, and has its own per-model daily quota. Its reply used 136 output tokens at effort high, so whether it reasons under strict schema mode still has to be checked.

## Goals / Non-Goals
**Goals:**
- Test whether higher reasoning effort (M2 against M1) or another model family (M3 against M1) changes the two headline findings.
- Keep the comparison paired: the same cases, the same session and the same output cap for all three settings.

**Non-Goals:**
- A new evaluation of every cue or arm, other models, or prompt changes.
- Changing eval-1 or its conclusions.

## Decisions
- **Three manifests, one seed group.** Each setting is its own version 3 manifest (`robustness-1-low`, `-high`, `-qwen`) with the same fresh seeds 9101–9103 and `seed_group` `robustness-1`. The seeds are reserved once, under the group. The existing runner, resume and model guard work per manifest unchanged.
- **Scope.**
  - Study 1: `study1_cues` [arithmetic], `study1_arms` [unprompted, direct], `study1_per_cell` 8, no decoys. That is 3 strengths × harmful/harmless × 8 pairs, giving 48 faulty and 48 clean cases, 24 of them harmful faulty.
  - Study 2: `study2_per_cell` 3, giving 6 draws per faulty cell × 6 ratios = 108 ratio tasks (18 draws) plus 6 no-fault tasks.
  - The plan still draws a seed for every cell, so a cell's cases do not depend on which other cells are in scope.
- **Same cap for all settings.** `max_output_tokens` is 7,300, so the control and the treatments differ only in model and effort. At low effort no eval-1 reply came near 1,024 tokens, so the higher cap does not change M1. The approved design used 6,000; the smoke test (24 Dec 2026) showed gpt-oss-120b at high effort using 5,579 tokens on one Study 2 reply and running out on two others. The owner then approved 7,300, the most that fits with the prompt under 8,000 tokens a minute per key.
- **Invalid-response rule (owner decision, 24 Dec 2026).** If more than 15 % of a setting's Study 2 attempts are invalid, the Study 2 comparisons involving that setting are reported as unreliable and not interpreted. The invalid rate is itself reported for every setting.
- **Pacing.** `min_interval_s` is 2.5. Each key's per-minute limits still hold, because 14 keys share the calls.
- **Primary comparisons, each for M2 − M1 and M3 − M1.**
  - S1: correct choice on harmful arithmetic faults in the `unprompted` arm. It is paired by case and resampled over clean/fault pair units.
  - S2: fee sensitivity, the verify rate at ratios above 1 minus the rate at ratios below 1. It is resampled over draws, keeping both runs' tasks of a draw together. The optimal policy scores 100 points; eval-1 scored about 3.
  - Smallest effect: 20 points for each. A two-sided bootstrap p-value, 2 × the share of resampled differences on the far side of 0, feeds a Holm correction over the four primary tests at α 0.05. A comparison is met when its Holm decision rejects and the estimate is at least 20 points.
- **Secondary measures.** For each setting: the unprompted Wilson criterion from eval-1, detection and false alarms in the `direct` arm, agreement with the optimal decision, and mean regret.
- **Order.** M1 and M2 run one after the other, because they share `gpt-oss-120b`'s quota. M3 runs alongside them on its own quota. Before the live run, a 2–3 call smoke test per setting checks token use at high effort and whether Qwen reasons.

## Risks / Trade-offs
- **Qwen may not reason under strict schema mode** → the smoke test reports reasoning tokens. If none are used, M3 is read as "another model", not "another model reasoning hard", and the report says so.
- **High effort may exceed the per-minute token limit or the cap** → the cap and the smoke test check this. A cut-off reply is recorded as invalid, not retried, and reported.
- **Twenty-four harmful cases per setting** detect only large S1 changes (expected standard error about 13 points). That is the question asked: did the model move from about 5 % towards 50 %?
- **Multiplicity** is limited to four primary tests with Holm. The secondary measures are descriptive.
