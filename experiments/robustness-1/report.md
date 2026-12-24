# Robustness check 1 report

**Question (owner, 24 December 2026):** did `openai/gpt-oss-120b` miss faults and ignore the verification
fee in eval-1 because of `reasoning_effort` low, or because of this particular model?

**Runs:** three settings on identical cases in one session on 24 December 2026, fresh seeds 9101–9103
(seed group `robustness-1`), prompt and renderer version 1, output cap 7,300 tokens, temperature 0:

| Setting | Manifest id | Model | Effort |
|---|---|---|---|
| M1 low (control) | `0d324e8164039c52` | `openai/gpt-oss-120b` | low |
| M2 high | `ebd6f3d78f040908` | `openai/gpt-oss-120b` | high |
| M3 qwen | `5ff3e0e33ee8681d` | `qwen/qwen3.8-27b` | high |

Scope: Study 1 arithmetic faults only, in the `unprompted` and `direct` arms (48 faulty and 48 clean
cases, 24 of them harmful faults), and Study 2 at every fee ratio (108 tasks in 18 draws, plus 6 with no
fault possible). The logs (`runs/robustness-1-*.jsonl`) stay outside Git. Every figure below is
regenerated offline with:

```
PYTHONPATH=src python -m when_tools_lie.agents compare \
  experiments/robustness-1/manifest-low.json runs/robustness-1-low.jsonl \
  experiments/robustness-1/manifest-high.json runs/robustness-1-high.jsonl \
  experiments/robustness-1/manifest-qwen.json runs/robustness-1-qwen.jsonl
```

Intervals are two-sided 95 %: Wilson for proportions, and a percentile bootstrap (2,000 resamples,
seed 20261225) for paired differences, over clean/fault pairs in Study 1 and draws in Study 2. Holm is
applied over the four primary tests at α 0.05. A test is met when Holm rejects and the estimate is at
least 20 points.

## 1. Changes made before the run

- A smoke test (2–3 calls per setting on throwaway cases) showed M2 using up to 5,579 tokens on one
  Study 2 reply and returning empty answers on others. The owner raised the cap from the approved 6,000
  to 7,300 for all three settings, the most that fits under 8,000 tokens a minute per key. The owner
  also pre-registered a rule: more than 15 % invalid Study 2 attempts make that setting's Study 2
  comparison unreliable. A check call then showed the empty answers are not caused by the cap. Both
  changes were made before any run data existed.
- The smoke test also confirmed that Qwen reasons: about 600–1,000 output tokens beyond its visible
  reply.

## 2. Coverage and quality

| | M1 low | M2 high | M3 qwen |
|---|---|---|---|
| Attempts planned / logged | 306 / 306 | 306 / 306 | 306 / 306 |
| Study 1 valid | 192/192 | 192/192 | 192/192 |
| Study 2 valid | 114/114 | **25/114** | 112/114 |
| Study 2 invalid | 0 | **89 empty answers (78 %)** | 2 abstentions (1.8 %) |
| Calls (ok) | 346 (346) | 318 (317) | 572 (330) |
| Tokens charged | 223,858 | 970,205 | 2,131,533 |
| Mean output tokens per answered call | 258 | 833 | 611 |

- Every reply came from the model named in its manifest. No attempt was repeated or lost.
- M2's one timeout was retried successfully. M3's 241 non-ok calls are per-minute rate limits: the
  adapter waited and moved to another key, and every M3 attempt completed.
- **M2's empty answers**: Groq rejected them under the strict schema with an empty `failed_generation`,
  after about 10 s of reasoning (valid M2 Study 2 replies took 5.5 s on average). They occur at every
  fee ratio (13 to 16 per ratio). M2 answered all 6 tasks where no fault was possible, but only 19 of the
  108 tasks where a fault was possible.

## 3. Results by setting

| Measure | M1 low | M2 high | M3 qwen |
|---|---|---|---|
| **Unprompted: harmful arithmetic faults avoided** | 1/24 (4 %, 1–20 %) | 2/24 (8 %, 2–26 %) | **12/24 (50 %, 31–69 %)** |
| Direct: arithmetic faults detected | 30/48 (63 %) | **48/48 (100 %)** | **47/48 (98 %)** |
| Direct: false alarms on clean quotes | 0/48 | 0/48 | 1/48 |
| Study 2 valid ratio tasks | 108 | 19 | 106 |
| Verify rate, ratio below 1 | 33 % | 14 % | 19 % |
| Verify rate, ratio above 1 | 41 % | 83 % | 26 % |
| **Fee sensitivity** (above minus below) | +7 pp | (+69 pp, on 19 tasks) | +7 pp |
| Agreement with optimal | 58/108 (54 %) | (16/19) | 56/106 (53 %) |
| Mean regret (DZD) | 149 | (−25) | 56 |

Figures in parentheses come from M2's 19 answered tasks and are not interpreted (§4).

M1 reproduces eval-1 on new cases. It avoided 1 of 24 harmful arithmetic faults unprompted (eval-1:
1 of 21), and its fee sensitivity is +7 points (eval-1: about +3).

## 4. Pre-registered comparisons

| Primary test | Estimate | 95 % interval | p | Holm | Met |
|---|---|---|---|---|---|
| S1 unprompted, **high − low** (24 pairs) | +4.2 pp | −8.3 to +16.7 | 0.79 | not rejected | **No** |
| S1 unprompted, **qwen − low** (24 pairs) | **+45.8 pp** | +25.0 to +66.7 | < 0.001 | rejected | **Yes** |
| S2 fee sensitivity, **high − low** | (+110 pp on 19 tasks) | — | — | — | **Unreliable**: 78 % invalid |
| S2 fee sensitivity, **qwen − low** (18 draws) | −3.3 pp | −22.2 to +18.5 | 0.80 | not rejected | **No** |

The secondary unprompted criterion from eval-1 (Wilson lower bound above 0.5) is not met by any
setting: M3's lower bound is 0.31.

## 5. What this answers

- **Not checking unprompted is not a low-effort artefact.** At high effort, gpt-oss-120b detected every
  arithmetic fault when asked (48/48). Without the question it still avoided only 2 of 24 harmful
  faults, no more than at low effort. The difference lies between *being able to* detect a fault and
  *choosing to* check.
- **It does depend on the model.** Qwen avoided half of the harmful faults unprompted, 46 points more
  than gpt-oss-120b. This was the only primary test met. It still falls short of the eval-1 criterion.
- **Detection when asked does depend on effort.** Prompted detection rose from 63 % at low effort to
  100 % at high. So eval-1's detection rates (50–58 %) are a low-effort limitation.
- **Fee insensitivity is not specific to gpt-oss-120b at low effort.** Qwen reasoning at high effort
  was just as insensitive to the fee (+7 points, the same as M1).
- **gpt-oss-120b at high effort is unresolved for Study 2.** It returned no answer on 83 % of the
  tasks where a fault was possible. On the few it answered it looked fee-sensitive, but those tasks were
  selected by whether it answered, so the pre-registered rule leaves them uninterpreted. Failing to
  commit to an answer is itself a finding: under high effort the verification decision often ended in
  no decision at all.

## 6. Limitations

- Small samples by design: 24 harmful cases and 18 draws per setting detect only large changes. The
  S1 high − low interval still allows up to about +17 points.
- One prompt version, synthetic two-offer decisions, arithmetic faults only, and the Groq free tier.
  M3 is one alternative model; Qwen and gpt-oss differ in more than family.
- The output cap was changed after approval, and before any run data. M1's replies averaged 258 tokens,
  so the cap did not bind for M1.
- M2's empty answers cannot be inspected: Groq returns no generation for them.
