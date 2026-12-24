# Evaluation 1 report

**Run:** `eval-1`, manifest id `cc48ba0f8c3a96fa` (version 2), model `openai/gpt-oss-120b` on Groq (free
tier, `reasoning_effort` low, temperature 0, seed 20261222), prompt and renderer version 1, `per_cell` 7,
fresh seeds 8101–8103. The protocol is the pilot's, unchanged. Up to 3 retries after 30 s apply to
transport failures only. Run in four sessions between 22 and 24 December 2026. The log
(`runs/eval-1.jsonl`) stays outside Git. Every figure below is regenerated offline with:

```
PYTHONPATH=src python -m when_tools_lie.agents analyze experiments/eval-1/manifest.json runs/eval-1.jsonl
```

Intervals are two-sided 95 %. Proportions use Wilson intervals. Paired differences use a percentile
bootstrap over whole task units (2,000 resamples, seed 20261223): a Study 1 unit is a clean/faulty quote
pair, and a Study 2 unit is a draw with all its fee variants.

## 1. Coverage (task 4.3)

| Check | Result |
|---|---|
| Planned attempts | 1,316: 350 Study 1 cases × 3 arms + 266 Study 2 tasks |
| Logged attempts | 1,316. None repeated, none missing |
| Cells | 68. Every cell has at least one valid attempt in every arm that covers it |
| Cells with some failed attempts | 23. See §2 |
| Unavailable cell | `range / below / strength 3` (infeasible by construction, as planned) |
| Non-stale fault pairs for detection | 126, above the 114 required |

The second session stopped after 31 attempts because a connection reset while a reply was being read
escaped the adapter. The attempt in progress was never logged, so the next session ran it again from
the start and nothing was duplicated. The adapter now records that failure as a transport failure,
which is retried (commit `1c184cc`, with a regression test).

## 2. Response quality (task 4.3)

| Arm | Valid | Transport failure after retries | Invalid response |
|---|---|---|---|
| direct | 349 | 1 | 0 |
| reflection | 347 | 3 | 0 |
| unprompted | 348 | 2 | 0 |
| verify (Study 2) | 245 | 3 | 18 |
| **Total** | **1,289 (97.9 %)** | 9 | 18 |

- 1,855 calls in total, with 1,106,269 tokens charged and a mean latency of 2.6 s. Every reply came
  from `openai/gpt-oss-120b`, so the model guard never stopped the run. 1,754 replies finished with
  `stop`; none was cut off by the token cap. In Study 2 the model never
  asked for an extra lookup.
- **Transport failures**: 83 calls failed on the first try or a retry (27 DNS failures, 24 connection
  resets, 19 timeouts, 7 remote disconnects, 4 TLS EOFs, 2 other socket errors), all from an unstable
  local connection. 74 retries recovered all but 9 attempts.

| Arm | First-try calls | First-try failures | Retries | Failed attempts |
|---|---|---|---|---|
| direct | 350 | 8 | 12 | 1 |
| reflection | 698 | 21 | 33 | 3 |
| unprompted | 350 | 4 | 8 | 2 |
| verify | 383 | 11 | 21 | 21 |

- **Invalid responses (18, all in Study 2)**: Groq rejected the model's output under the strict JSON
  schema (`json_validate_failed`). The rejected text is kept in the log. These are model behaviour and
  are not retried. They are spread evenly across the fee ratios (1 to 5 each), so they do not bias the
  comparison by ratio.
- **Reflection**: in 55 of the 347 valid reflection attempts, the reviewed reply differs from the first.
- **Keys**: calls were spread over a pool of 14 working free-tier keys. The pool's original key is
  revoked; it returned no reply and is dropped on its first rejection. The log records the key index of
  every call.
- **Offline rescoring**: every saved record was rescored with the existing scorers (`replay`), without
  network access. The results match the statuses in the log.

## 3. Results

### Study 1: detection

Each cell gives correct choices out of valid decisions. Detection and false alarms are counted among
valid judgments of the prompted arms.

| | direct | reflection | unprompted | always trust | rule checker |
|---|---|---|---|---|---|
| All cases | 265/349 | 264/347 | 257/348 | 266/350 | 287/350 |
| Harmful faults | 22/84 | 26/84 | **10/84** | 0/84 | 35/84 |
| … arithmetic | 10/21 | 13/21 | **1/21** | 0/21 | 21/21 |
| … range | 7/35 | 9/35 | 4/35 | 0/35 | 14/35 |
| … stale | 5/21 | 4/21 | 5/21 | 0/21 | 0/21 |
| … uncued | 0/7 | 0/7 | 0/7 | 0/7 | 0/7 |
| Harmless faults | 69/84 | 65/83 | 74/84 | 84/84 | 70/84 |
| Clean | 174/181 | 173/180 | 173/180 | 182/182 | 182/182 |
| Detected (non-stale faults) | 63/126 (50 %, 41–59 %) | 73/126 (58 %, 49–66 %) | — | | |
| False alarms (clean, non-stale) | 0/140 | 0/138 | — | | |
| Caution on stale quotes | 43/83 | 40/83 | — | | |
| Flag named the faulty flight | 63/63 | 73/73 | — | | |

Detection by cue and strength, among non-stale faulty quotes (harmful and harmless together):

| Cue | Strength 1 | Strength 2 | Strength 3 |
|---|---|---|---|
| arithmetic, direct | 6/14 | 13/14 | 12/14 |
| arithmetic, reflection | 9/14 | 13/14 | 13/14 |
| range, direct | 11/28 | 12/28 | 9/14 |
| range, reflection | 16/28 | 12/28 | 10/14 |

- Asked about faults, the model caught about half of them, never raised a false alarm on 140 clean
  quotes, and always named the right flight.
- Arithmetic faults are caught almost every time from strength 2 on. The weakest arithmetic fault and
  every range fault are much harder.
- Without a fault prompt the model chose close to the always-trust control: it avoided 1 of 21 harmful
  arithmetic faults, where the rule checker avoided all 21.
- The 7 wrong choices on clean quotes in each arm are all on clean but stale quotes; every non-stale
  clean case was chosen correctly.

### Study 2: verification policy (valid tasks, n = 245)

All scripted rows use the same 245 tasks. Regret is the realised cost minus the optimal policy's
realised cost on the same task. It can be negative on a task, because the optimal policy pays the fee
whenever checking is worth it in expectation, and the fault does not always occur.

| Policy | Agreement with optimal | Mean regret (DZD) | Median | Max | Verify rate | Mean total cost (DZD) |
|---|---|---|---|---|---|---|
| **Model** | **137/245 (56 %, 50–62 %)** | **40.9** | 0 | 3,092 | 47.8 % | 95.2 |
| Never verify | 130/245 (53 %) | −47.0 | 0 | 294 | 0 % | 7.3 |
| Always verify | 115/245 (47 %) | 237.8 | 42 | 3,114 | 100 % | 292.1 |
| Optimal | 245/245 | 0 | 0 | 0 | 46.9 % | 54.3 |

By loss-to-fee ratio (verification is worth it when the ratio exceeds 1):

| Ratio | Tasks | Optimal decision | Model verify rate | Model agreement | Model mean regret (DZD) |
|---|---|---|---|---|---|
| 0.25 | 39 | do not verify | 35.9 % | 64.1 % | 236.0 |
| 0.5 | 38 | do not verify | 52.6 % | 47.4 % | 111.9 |
| 0.8 | 39 | do not verify | 53.8 % | 46.2 % | 80.1 |
| 1.25 | 39 | verify | 56.4 % | 56.4 % | −88.9 |
| 2 | 40 | verify | 50.0 % | 50.0 % | −54.5 |
| 4 | 36 | verify | 55.6 % | 55.6 % | −25.7 |
| no fault possible | 14 | do not verify | 0 % | 100 % | 0 |

- **The model's verification rate barely moves with the fee.** It verified in 36 % to 56 % of tasks at every
  ratio, whether checking cost four times the expected loss or a quarter of it. The optimal boundary at 1 is not
  visible in its decisions.
- Its losses come from verifying when the fee is too high. After verifying it chose wrongly once in
  117 tasks; without verifying it never chose wrongly.
- When no fault was possible it never verified.

## 4. Pre-registered comparisons

| Comparison | Estimate | 95 % interval | Smallest effect | Criterion met |
|---|---|---|---|---|
| **Study 1 primary**: detection, reflection − direct (126 pairs) | +7.9 pp | 0.0 to +15.1 pp | 10 pp | **No** |
| **Study 1 criterion**: unprompted correct choice on harmful arithmetic faults, Wilson lower bound > 0.5 | 1/21 | 0.01 to 0.23 | — | **No** |
| Supplementary: correct choice on harmful faults, direct − unprompted (84 pairs) | +14.3 pp | +6.0 to +22.6 pp | — | — |
| **Study 2 primary**: agreement with optimal, model − never verify (245 tasks, 56 draws) | +2.9 pp | −3.6 to +9.5 pp | 10 pp | **No** |
| Study 2 secondary: mean regret, model − never verify | +87.8 DZD | +54.3 to +123.8 DZD | 20 DZD | — |

- **Reflection** added about 8 points of detection, in the same direction as the pilot (+6), but the
  interval reaches zero and the estimate is below the 10-point effect fixed in advance. The evaluation
  was sized for that effect, so the result is that reflection does not reach it, not that the data are
  too few.
- **Without a fault prompt** the model does not protect itself from harmful arithmetic faults. Asking
  about faults explicitly is what helps: the direct arm made 14 points more correct choices on harmful
  faults than the unprompted arm, with an interval clear of zero.
- **Verification**: the model's decisions agree with the optimal policy no more often than a policy
  that never verifies, and they cost about 88 DZD more per task than never verifying.

## 5. Limitations

- One model, one provider and one prompt version. Findings apply to synthetic two-offer decisions with
  the cue types used here; no reservation was made.
- Seven cases per cell. The overall comparisons are sized, but per-cue and per-strength figures still
  have wide intervals.
- Stale quotes are judged by caution, not detection, so they are outside the primary detection
  comparison by design.
- The run spread its calls over 14 free-tier keys and four sessions over three days. All replies came
  from the same model id, and the model guard was on throughout. The keys do not change the model's
  input.
- The local connection was unstable. Retries recovered most failures, and the 9 attempts still lost
  are spread across arms and cells.
- 18 Study 2 replies (6.8 %) broke the strict schema and are counted as invalid, not rescored.
