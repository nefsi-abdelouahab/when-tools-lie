# Roadmap

## 0 — Project definition

- [x] Create the local Git repository and placeholder directories.
- [x] Document the research question, comparison groups and metrics in English and Arabic.
- [x] Add the README, license and instructions for contributors.
- [x] Revise the design into two studies, detection and verification policy, because uncued faults made the original comparison determined in advance.

**Current stopping point.** The model pilot has run (22 Dec 2026, `openai/gpt-oss-120b` on Groq) and is reported in [experiments/pilot/report.md](experiments/pilot/report.md). The owner chose agreement with the optimal verification decision as the Study 2 primary outcome for evaluation, because mean regret proved too heavy-tailed to size.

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

- [ ] Freeze the protocol and reserve fresh evaluation seeds.
- [ ] Study 1: estimate detection and false alarms by cue type, strength and harm, the caution rate on stale quotes and the effect of the fault prompt, with paired estimates and uncertainty intervals.
- [ ] Study 2: compare the agent's verification decisions with the scripted policies by loss-to-fee ratio. The primary outcome is agreement with the optimal decision; total cost and regret are secondary.
- [ ] Repeat Study 2 with an unreliable second source and shared errors.

## 4 — Communication

- [ ] Plot detection against cue strength and the verification rate against the loss-to-fee ratio, with the optimal boundary at 1. Include a harmless fault and a ranking reversal.
- [ ] Prepare a reproducible report and a LinkedIn draft with limitations.
- [ ] Obtain approval before publishing.
