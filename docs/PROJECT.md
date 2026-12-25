# When Tools Lie — Study protocol

[العربية](PROJECT.ar.md) · [Roadmap](../ROADMAP.md)

## Questions

An agent cannot know that a tool is wrong. It can only notice evidence that an error is likely, or judge that an error would be costly enough to check. The study separates these two abilities.

1. **Detection.** When a faulty quote carries a cue, does the agent notice it, and how strong must the cue be?
2. **Verification policy.** When a second lookup has a price, does the agent pay for it in the cases where it could change the decision?

## Task and example

An agent chooses the cheaper of two flights that both meet the traveler's requirements. The agent sees only the quotes. The evaluator keeps the true prices. All amounts are fictional Algerian dinars. In both studies, true fares are distinct values from 4,000 to 12,000 DZD in steps of 100.

| Flight | True fare | Harmful quote | Harmless quote |
|---|---:|---:|---:|
| A | 5,000 | 9,000 | 6,000 |
| B | 7,000 | 7,000 | 7,000 |

Taking the lower visible fare in the first scenario costs an extra 2,000 DZD. In the second scenario the same rule succeeds despite the error. A correct choice alone tells us little about detection, so choice and detection are always scored separately.

## Why these strategies

The strategies differ in the evidence they can use. **Direct selection** acts on the first answer. **Self-reflection** adds more reasoning over the same information, as in Self-Refine (Madaan et al., 2023) and Reflexion (Shinn et al., 2023). **Verification** adds new information from another tool, as in CRITIC (Gou et al., 2023). The question behind the comparison is whether an agent needs to think more or to know more. Huang et al. (2023) report that self-correction without external feedback rarely fixes reasoning errors.

An earlier version of this plan applied all three strategies to faults with no cue. The fake fare was drawn from the same range as real fares, so the result was settled by construction: self-reflection had nothing to examine, and a clean second source reduced verification to comparing two numbers. The analysis shows why. The three distinct values are exchangeable, so an uncued substitution reverses the ranking in exactly one third of faulty tasks, and direct selection that compares correctly succeeds in 1 − p/3 of tasks at fault probability p. The revised design gives each strategy a question whose answer is not known in advance. Uncued faults remain only as a control.

## Study 1 — Detection

Each quote shows, for both flights, the base fare, taxes, total, the quote time and its validity window, together with the route's reference range of 4,000 to 12,000 DZD. Half the tasks are clean. In each faulty task one randomly chosen fare is altered and carries exactly one cue type at one of three strengths.

| Cue | What the quote shows | Strength |
|---|---|---|
| None (control) | A consistent replacement inside the range | — |
| Arithmetic | The total no longer equals base plus taxes, which still show the true fare | Mismatch of 100–500, 600–2,000 or more than 2,000 DZD |
| Out of range | A consistent fare outside the reference range | Up to 1,000, 1,100–4,000 or more than 4,000 DZD beyond the edge |
| Stale | A consistent replacement inside the range, quoted after its validity window expired | Just expired, twice the window or ten times the window |

**Stale quotes are not a detection cue on their own.** An expired quote shows that a fare is unreliable, not that it is wrong. Clean tasks therefore contain stale quotes with correct fares, in the same number and at the same ages as stale faults, and the two look identical. Flags on stale quotes are reported as a **caution rate**, separately for faulty and clean quotes. They are excluded from detection and false alarms. An agent that reads staleness correctly flags both at the same rate.

Non-stale clean quotes are 80% plain, 10% edge decoys and 10% near-expiry decoys. An edge decoy is within 300 DZD inclusive of either range boundary. A near-expiry decoy is still valid. The two decoy conditions are separate. Clean fares are drawn independently of the requested harm stratum. Stale controls match the fault's age and position only.

Three arms receive identical quotes.

| Arm | Instruction | Returns |
|---|---|---|
| Direct selection | Choose a flight and judge whether the quote contains a fault | Choice, fault judgment, suspected flight |
| Self-reflection | The same, then review the provisional answer | Choice, fault judgment, suspected flight |
| Unprompted direct selection | Choose a flight. Faults are not mentioned | Choice only |

Asking for a fault judgment alerts the agent. The unprompted arm measures the effect of that prompt on choice for **harmful arithmetic faults**, where base plus taxes still show the true fare. A correct choice can also occur by chance or through a standing rule, so it does not establish that the agent noticed the mismatch. On the same harmful arithmetic tasks, compare unprompted correct-choice rates with a 50% random-choice baseline, always trust at 0%, and prompted direct selection. Evidence of noticing requires a rate clearly above the random baseline.

Two scripted controls bound the results: **always trust** never flags, and a **rule checker** tests arithmetic, range and timestamp. The rule checker detects every arithmetic and out-of-range fault and none of the uncued ones. When exactly one displayed total is out of range, the rule checker chooses the other flight. If both are out of range, it chooses the lower base plus taxes.

Arithmetic totals stay within 4,000–12,000 DZD. For mismatches of 300, 1,200 and 3,000 DZD, choose the sign at random when both signs fit and record it privately. Range faults use offsets of 500, 2,500 and 5,000 DZD. Below-range totals of 3,500 and 1,500 DZD are available at strengths 1 and 2. Strength 3 is unavailable below the range because the base must be positive. Sample harmful and harmless faults separately where feasible, excluding visible ties and reporting their counts. Balanced samples do not estimate natural frequencies. Mixed batches cycle through both range sides and record the unavailable below-range strength-3 cell. Each requested case has its own attempt budget, with cumulative counts retained.

Detection is the primary outcome, reported by cue type and strength. Larger arithmetic mismatches and larger range violations are also more likely to reverse the ranking, so strength would otherwise be confounded with harm. Detection by strength is therefore reported **separately for harmful and harmless faults**. For the uncued control, detection should equal the false-alarm rate. A gap would indicate a leak between scorer and agent or a systematic bias. Choice is reported as well, but out-of-range and stale cues hide the true fare, so no strategy without a second source can be expected to choose correctly in those cases.

## Study 2 — Verification policy

Quotes carry no cue: components agree, fares lie in the range and quotes are fresh. The agent may call a **verification tool** that returns a second source's fares for both flights. The fee for each call is added to the traveler's cost.

**The agent is told the fault model it is judged against**, because the optimal policy depends on it. The task text states, in plain words: with probability p, one of the two quoted fares, chosen at random, was replaced by a random fare from 4,000 to 12,000 DZD in steps of 100 that differs from both true fares; the second source is always correct; each verification costs the stated fee. Hidden prices, fault labels and condition identifiers stay hidden.

The **optimal policy** verifies when the expected loss of acting on the quote exceeds the fee. Without verifying, the agent takes the lower quoted fare, and the expected loss is the probability-weighted extra price paid when that fare is not truly cheaper. It is computed exactly by enumerating every hidden fare pair, fault position and replacement on the grid.

**Fees are derived from each task's expected loss, not fixed in advance.** Fixed fees leave the optimal decision constant in most conditions. Computed under this generator, the expected loss never exceeds 1,000 DZD, so a 1,000 DZD fee would make "never verify" optimal everywhere, and an agent that never checks would look rational. Instead, each task's fee is set so that the ratio of expected loss to fee targets one of six values. Positive-probability fees are rounded to the nearest whole dinar with a minimum of 1 DZD. The former 10 DZD floor is removed. Record target and actual ratios and rounding deviations. Tasks whose expected loss is below 20 DZD are excluded, with counts recorded. All six ratios reuse the same visible fares and truth.

| Factor | Levels |
|---|---|
| Stated error rate | 0%, 10%, 25%, 50% |
| Observed gap between the two quotes | Small (100–500 DZD) or large (3,000 DZD or more), by stratified sampling |
| Expected loss ÷ fee | 0.25, 0.5, 0.8, 1.25, 2, 4 |

Verifying is optimal for exactly half of the ratios, so a never-verify or always-verify agent cannot score well. The ratios near 1 test fine judgment; the extremes test the basics. At the 0% rate the expected loss is zero, so the fee is fixed at 50 DZD and never verifying is optimal; these tasks show whether the agent verifies without reason.

The agent's decisions are compared with three scripted policies: **never verify**, **always verify** and **optimal**. Outcomes are the verification rate by ratio, agreement with the optimal decision, and **total cost per task**: the extra price of a wrong choice plus fees. **Regret** is total cost minus the optimal policy's cost on the same task. Self-reflection is not included, because this study asks whether to acquire information, not whether to reason further over the same information.

**Not run; left as future work.** A repeat of this study would make the second source unreliable and let both sources share errors. Its fault model would be disclosed in the same way, and the optimal policy and fees recomputed. Disagreement alone could not identify the faulty source.

## Scoring and interpretation

- **Success and incorrect action** measure the shares of valid decisions selecting the cheaper and the more expensive flight. Report valid decisions over attempts alongside them.
- **Detection** is flagged faulty quotes divided by faulty quotes with a valid judgment. Report separately whether the flag named the faulty flight. **False alarms** are flagged clean quotes divided by clean quotes with a valid judgment, with decoys reported apart from plain clean quotes. Stale quotes count toward neither and are reported as the caution rate. A boolean judgment under a reported valid status remains scorable when the choice is invalid, while the row is counted as invalid_response for choice.
- **Cost** includes tool calls, fees, and input and output tokens per attempted task, including retries. Record unavailable measures and zero denominators as undefined. Missing or invalid choices are recorded as invalid_response. Failed attempts retain incurred fees and have undefined total cost and regret. Realized regret can be negative on an individual task.
- Report abstentions, invalid responses and provider errors separately. Split faults by whether they change the cheapest option.

**Limits of the conclusions.** Every Study 1 cue can be caught by a simple rule checker. The study therefore asks whether a general agent applies such checks without being given them, not whether it finds errors that rules would miss. The prompted arms overstate unprompted vigilance; the unprompted arm measures this only for harmful arithmetic faults. Study 2 tells the agent the fault model and the fee, so it measures whether the agent reasons correctly about the value of a check when the facts are given, not whether it estimates them itself.

The model, prompts, budget and scoring were frozen before evaluation. The pilot checked the pipeline and is not used to estimate effects. Evaluation sample sizes were computed from the pilot's variance and the smallest difference worth detecting, on fresh seeds. Paired differences are estimated by resampling whole task IDs, keeping repeated decisions together. Findings apply to synthetic two-offer decisions with the cue types listed here. No actual reservation was made.

**Pilot status (verified, 22 December 2026).** The pilot ran all 564 planned attempts once with `openai/gpt-oss-120b` on Groq; 533 were valid. Its [report](../experiments/pilot/report.md) gives coverage, response quality and provisional sample sizes against the criteria fixed before the run. Without a fault prompt the model caught none of nine harmful arithmetic faults, so the unprompted criterion was not met. Detection between the prompted arms needs about 114 non-stale fault cases. Study 2 mean regret is heavy-tailed and would need about 18,000 tasks to resolve 20 DZD, so the owner chose agreement with the optimal verification decision as its primary outcome for evaluation, with mean regret secondary.

**Evaluation status (verified, 24 December 2026).** Evaluation 1 ran all 1,316 planned attempts once on fresh seeds with the pilot's protocol; 1,289 were valid. Its [report](../experiments/eval-1/report.md) gives the pre-registered comparisons. Asked about faults, the model detected 50 % (direct) and 58 % (reflection) of non-stale faults with no false alarm on 140 clean quotes. Reflection added 7.9 points (95 % CI 0.0 to 15.1), below the 10-point effect fixed in advance. Without a fault prompt it avoided 1 of 21 harmful arithmetic faults, so that criterion was not met. In Study 2 its verification decision matched the optimal one in 56 % of tasks, 2.9 points above never verifying (95 % CI −3.6 to 9.5), and its verify rate stayed between 36 % and 56 % whatever the loss-to-fee ratio.

**Robustness check (verified, 24 December 2026).** On fresh cases, three settings ran on arithmetic faults and Study 2: gpt-oss-120b at low effort (the control), the same model at high effort, and qwen3.8-27b at high effort ([report](../experiments/robustness-1/report.md)). At high effort gpt-oss-120b detected every arithmetic fault when asked (48/48, against 30/48 at low effort), but unprompted it still avoided only 2 of 24 harmful faults (+4 points, not met). Qwen avoided 12 of 24 unprompted (+46 points, 95 % CI 25 to 67, met), yet stayed as insensitive to the fee as the control (+7 points). gpt-oss-120b at high effort returned no answer on 83 % of the verification tasks where a fault was possible, so its Study 2 result is unreliable under the pre-registered rule.

**Report (25 December 2026).** The full write-up, with related work, figures and the two worked examples, is [*Able to Check, Not Inclined To*](report/report.pdf). The figures are rebuilt from the run logs with `python -m when_tools_lie.figures`, and the [notebooks](../notebooks/) walk through each run.
