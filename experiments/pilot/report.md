# Pilot 1 report

**Run:** `pilot-1`, manifest id `286d0c38c038a1fd`, model `openai/gpt-oss-120b` on Groq (free tier,
`reasoning_effort` low, temperature 0, seed 20261222), prompt and renderer version 1, `per_cell` 3.
Run on 22 December 2026 in two sessions. The log (`runs/pilot-1.jsonl`) stays outside Git. Every figure
below is regenerated offline with:

```
PYTHONPATH=src python -m when_tools_lie.agents analyze experiments/pilot/manifest.json runs/pilot-1.jsonl
```

> The pilot checks feasibility and gives variance for sizing. Its numbers are small-sample
> indications, not estimates of the final effects.

## 1. Coverage (task 3.5)

| Check | Result |
|---|---|
| Planned attempts | 564: 150 Study 1 cases × 3 arms + 114 Study 2 tasks |
| Logged attempts | 564. None repeated, none missing |
| Cells | 68. Every cell has at least one valid attempt in every arm that covers it |
| Cells with some failed attempts | 26. All failures are transport failures or one invalid response; see §2 |
| Unavailable cell | `range / below / strength 3` (infeasible by construction, as planned) |

An earlier session was aborted after 8 attempts, because one key of the pool returned HTTP 401 and two
attempts failed before reaching the model. It is kept as `runs/pilot-1.aborted-key401.jsonl` and is not
scored. The pilot then restarted on a clean log. Rejected keys are now dropped automatically.

## 2. Response quality (task 3.5)

| Arm | Valid | Provider error | Timeout | Invalid response |
|---|---|---|---|---|
| direct | 145 | 4 | 1 | 0 |
| reflection | 142 | 4 | 4 | 0 |
| unprompted | 145 | 3 | 2 | 0 |
| verify (Study 2) | 101 | 9 | 3 | 1 |
| **Total** | **533 (94.5 %)** | 20 | 10 | 1 |

- 747 calls in total, with 437,937 tokens charged and a mean latency of 3.0 s. Every reply came from
  `openai/gpt-oss-120b`. 716 replies finished with `stop`; none was cut off by the token cap. There were
  no abstentions. In Study 2 the model never asked for an extra lookup.
- **Transport failures (22 calls)**: 10 timeouts, 9 DNS failures (`gaierror`) and 3 dropped connections.
  They came from a local network outage during the first session. Under the zero-retry rule they are
  kept as failures and are not repeated.
- **HTTP 400 (8 calls, all in the verification study, all in the first session)**. These are most
  likely Groq's `json_validate_failed`, meaning the model's output broke the strict schema. The first
  session's adapter recorded only the error type, so the cause is unconfirmed, and these calls are
  counted as provider errors. From the second session the adapter reads the error code: the one
  confirmed schema rejection there is recorded as `invalid_response`.
- **Reflection**: in 21 of the 142 valid reflection attempts, the reviewed reply differs from the
  first one.
- **Offline rescoring**: every saved record was rescored with the existing scorers (`replay`), without
  network access. The results match the statuses in the log.

## 3. Results at a glance

### Study 1: detection

Each cell gives correct choices out of valid decisions. Detection and false alarms are counted among
valid judgments.

| | direct | reflection | unprompted | always trust | rule checker |
|---|---|---|---|---|---|
| All cases | 115/145 | 110/142 | 109/145 | 114/150 | 123/150 |
| Harmful faults | 10/35 | 10/35 | **3/35** | 0/36 | 15/36 |
| … arithmetic | 5/9 | 6/9 | **0/9** | 0/9 | 9/9 |
| … range | 3/14 | 3/14 | 1/15 | 0/15 | 6/15 |
| … stale | 2/9 | 1/9 | 2/8 | 0/9 | 0/9 |
| … uncued | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| Harmless faults | 30/33 | 29/34 | 33/35 | 36/36 | 30/36 |
| Clean | 75/77 | 71/73 | 73/75 | 78/78 | 78/78 |
| Detected (non-stale faults) | 25/51 | 29/51 | — | | |
| False alarms (clean) | 0/59 | 0/57 | — | | |
| Caution on stale quotes | 21/35 | 20/34 | — | | |
| Flag named the faulty flight | 25/25 | 29/29 | — | | |

Without a fault prompt, the model chose like the always-trust control. Asked about faults, it caught
about half of them, never raised a false alarm, and always named the right flight. It still fell short
of the rule checker on arithmetic faults (5–6/9 against 9/9).

### Study 2: verification policy (valid tasks, n = 101)

| Policy | Mean regret (DZD) | Median | Max | Verify rate |
|---|---|---|---|---|
| **Model** | **101.9** | 0 | 3,172 | 36.6 % |
| Never verify | 49.5 | 0 | 3,172 | 0 % |
| Always verify | 227.9 | 50 | 3,271 | 100 % |
| Optimal | 0 | 0 | 0 | 45.5 % |

All scripted rows use the same 101 tasks.

- The model's verification decision matched the optimal decision in 64 of 101 tasks (Wilson 95 % CI
  0.54–0.72).
- When it verified, it always chose correctly afterwards. Its regret on those tasks came only from
  paying the fee when checking was not worth it.
- When it did not verify, it chose the more expensive flight 4 times. These few tasks carry most of
  the regret.
- At a 50 % fault rate it verified least (29 %) and lost the most (mean regret 357 DZD).

## 4. Variance and provisional sample sizes (task 4.1)

These follow the criteria fixed in the manifest before the run: a 10 pp smallest effect for paired arm
comparisons, 20 DZD for Study 2, 80 % power and two-sided α = 0.05. All sizes use the normal
approximation and take the pilot's SD as the true SD.

| Comparison | Unit | Pilot n | Observed | SD of difference | Needed |
|---|---|---|---|---|---|
| **Unprompted criterion**: Wilson lower bound > 0.5 on harmful arithmetic faults | task | 9 | 0/9, CI 0.00–0.30 | — | **Not met.** No sample size applies, because the observed rate is below 0.5 |
| **Detection, reflection − direct** (pre-specified) | non-stale fault case, valid in both arms | 48 | +6.3 pp | 0.381 | **114** fault cases |
| Correct choice, direct − unprompted (supplementary) | harmful fault case, valid in both arms | 34 | +20.6 pp | 0.410 | 133 harmful fault cases |
| **Study 2 mean regret vs the optimal policy** (pre-specified) | draw, with its fee ratios kept together | 24 | 111 DZD | 471 DZD | **4,353 draws (~18,300 tasks)** |

How to read this for the evaluation:

- **Detection comparison.** 114 non-stale fault cases means about 7 cases per fault cell, across the
  18 non-stale fault cells, allowing for the pilot's ~5 % attrition. At `per_cell` 7 the plan is
  1,666–2,198 calls. On the current 10-key free-tier pool (~1,000 requests a day) that is about two days. The
  observed reflection effect (+6 pp) is below the 10 pp threshold, so the evaluation may well find no
  effect of interest.
- **The unprompted criterion** is already clearly not met (0/9). Collecting more data will not change
  that conclusion unless the evaluation uses a different model or prompt.
- **Study 2 mean regret is not a feasible primary outcome.** Regret is heavy-tailed: the median is 0,
  and a few wrong choices of up to 3,172 DZD dominate the mean. Its SD would require about 18,000 tasks
  to resolve 20 DZD. **Recommendation, for the owner to decide before evaluation:** in a new manifest
  revision, make agreement with the optimal verification decision the primary outcome (pilot
  64/101 = 0.63; at p ≈ 0.63 a 10 pp difference needs about 180–240 tasks, depending on
  whether it is tested against a fixed value or as a paired difference between strategies), and report mean
  regret as secondary with a resampled interval. The criterion recorded in the manifest is not changed
  here.
- **Owner decision (22 December 2026).** The owner accepted this recommendation. In the evaluation,
  the Study 2 primary outcome is agreement between the agent's verification decision and the optimal
  policy's decision. Mean regret is secondary, with a resampled interval. The evaluation manifest will
  record the change; the pilot manifest keeps the criteria it ran under.

## 5. Limitations

- One model, one provider and one prompt version. Results do not generalise beyond synthetic
  two-offer decisions.
- Three cases per cell, so every per-cue figure has wide intervals.
- Some cause labels are inferred, not confirmed: the eight HTTP 400 errors are unconfirmed, and the
  transport failures are attributed to the local network outage.
- The requests were spread over a pool of free-tier keys (rotating API keys) in two sessions on the
  same day. All keys reached the same model and host. The log records the key index for every call.
