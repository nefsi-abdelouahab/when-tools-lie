# Roadmap

## 0 — Project definition

- [x] Create the local Git repository and placeholder directories.
- [x] Document the research question, comparison groups and metrics in English and Arabic.
- [x] Add the README, license and instructions for contributors.
- [x] Revise the design into two studies, detection and verification policy, because uncued faults made the original comparison determined in advance.

**Status: complete (25 December 2026).** All stages are done and the [report](docs/report/report.pdf) is published. The model pilot has run (22 Dec 2026, `openai/gpt-oss-120b` on Groq) and is reported in [experiments/pilot/report.md](experiments/pilot/report.md). The owner chose agreement with the optimal verification decision as the Study 2 primary outcome for evaluation, because mean regret proved too heavy-tailed to size. Evaluation 1 has run (22–24 Dec 2026, 1,316 attempts, 1,289 valid) and is reported in [experiments/eval-1/report.md](experiments/eval-1/report.md). None of its pre-registered criteria was met. A robustness check (24 Dec 2026, [experiments/robustness-1/report.md](experiments/robustness-1/report.md)) found that unprompted fault-checking depends on the model, not on reasoning effort, and that the fee insensitivity also holds for Qwen.

## 1 — Offline simulation

- [x] Generate Study 1 quotes with base fare, taxes, total, quote time, validity window and the route's reference range. Add uncued, arithmetic, out-of-range and stale faults at three strengths, plus clean decoys and clean stale quotes matched to the stale faults.
- [x] Generate Study 2 cases stratified by observed gap. Compute each task's expected loss by enumerating the fare grid, derive its fee from the target ratio, and check that verifying is optimal for exactly half the ratios.
- [x] Build the scripted controls (always trust, rule checker, never verify, always verify, optimal policy) and a scorer isolated from agent inputs.
- [x] Test reproducibility, the one-third reversal rate for uncued faults and hand-scored examples.

Exit when identical seeds reproduce the same cases, scripted controls reach their expected scores and hand-scored examples match the scorer.

## 1.1 — Simulation validity fixes

- [x] Isolate cues and add independent clean controls and harm strata.
- [x] Require explicit choices and pair verification cases across fee ratios.
- [x] Test the fixes and align the research protocols.
- [x] Cover mixed range sides, use per-case sampling budgets, score judgments independently and correct the rule checker's range choice.
- [x] Add multi-seed regressions and unprompted-arm reference comparisons.

## 2 — Model pilot

- [x] Choose a provider, model, prompts, response schema and call budget.
- [x] Implement direct selection, self-reflection, unprompted direct selection and the optional verification tool. Record calls, tokens, fees, errors and retries.
- [x] Review a small set of decisions covering every cue type, both Study 1 strategies and the extreme Study 2 settings. All 564 attempts are logged once; 533 are valid.
- [x] Compute evaluation sample sizes from the pilot's variance. Detection needs about 114 non-stale fault cases (per_cell 7); the unprompted criterion is not met (0/9); Study 2 mean regret would need about 18,000 tasks.

Exit when every attempt is accounted for and decisions can be rescored offline.

## 3 — Evaluation

- [x] Freeze the protocol and reserve fresh evaluation seeds (`eval-1`, seeds 8101–8103).
- [x] Study 1: estimate detection and false alarms by cue type, strength and harm, the caution rate on stale quotes and the effect of the fault prompt, with paired estimates and uncertainty intervals. Prompted detection 50 % (direct) and 58 % (reflection), no false alarms; reflection − direct +7.9 pp (0.0 to +15.1), below the 10-point effect. Unprompted: 1/21 harmful arithmetic faults avoided.
- [x] Study 2: compare the agent's verification decisions with the scripted policies by loss-to-fee ratio. The primary outcome is agreement with the optimal decision; total cost and regret are secondary. Agreement 56 %, +2.9 pp over never verifying (−3.6 to +9.5); the verify rate stays between 36 % and 56 % at every ratio.
- [x] Robustness check (owner request): gpt-oss-120b at high effort and qwen3.8-27b against low effort, on arithmetic faults and Study 2. Unprompted: high 2/24 vs low 1/24 (+4 pp, not met); Qwen 12/24 (+46 pp, met). Prompted detection 63 % → 100 % at high effort. Fee sensitivity: Qwen +7 pp, same as low; gpt-oss-120b high returned no answer on 83 % of fault-possible tasks, so its Study 2 result is unreliable.
- Not run, left as future work: repeat Study 2 with an unreliable second source and shared errors (report, §5.4).

## 4 — Communication

- [x] Plot detection against cue strength and the verification rate against the loss-to-fee ratio, with the optimal boundary at 1. Include a harmless fault and a ranking reversal.
- [x] Prepare a reproducible report and a LinkedIn draft with limitations.
- [x] Obtain approval before publishing. The owner approved publication on 25 December 2026.
