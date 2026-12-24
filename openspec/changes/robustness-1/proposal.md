## Why
Evaluation 1 (experiments/eval-1/report.md) found two clear weaknesses in `openai/gpt-oss-120b` at `reasoning_effort` low. Without a fault prompt it avoided 1 of 21 harmful arithmetic faults. Its decision to pay for verification barely responded to the fee. Both findings could come from the low reasoning effort or from this particular model rather than from the task. The owner asked, on 24 December 2026, for a small, separate check of that limitation before the results are communicated.

## What Changes
- Add a robustness check (`robustness-1`) with three settings run on identical cases in the same session:
  - M1: `openai/gpt-oss-120b`, effort low (a concurrent control);
  - M2: `openai/gpt-oss-120b`, effort high;
  - M3: `qwen/qwen3.8-27b`, effort high.
- Limit its scope to the two findings: Study 1 arithmetic faults only, in the `unprompted` and `direct` arms, and Study 2 at every fee ratio.
- Add manifest version 3. It gives each manifest a scope (cues, arms and a case count per study) and a seed group, so the three settings share one set of fresh seeds. Earlier manifests keep their plans and identities.
- Raise the output cap to 7,300 tokens for all three settings, because at high effort reasoning tokens count toward it. Lower the pacing to 2.5 s, because a 14-key pool allows it.
- Add an offline comparison across runs, paired by case, for the comparisons pre-registered here.
- Run live only after a separate owner approval of the three manifests. Report the results.

## Capabilities
### New Capabilities
- `robustness-check`: covers
  - scoped, versioned manifests that share a seed group;
  - the cross-run comparison and its multiplicity rule;
  - the robustness report.

### Modified Capabilities
None. Earlier manifests, plans and analyses are unchanged; version 3 fields are opt-in.

## Impact
- **Code**: `src/when_tools_lie/agents/` (manifest, plan scope, cross-run analysis, CLI), tests, `experiments/robustness-1/`, `experiments/reserved-seeds.json`, the report and the documentation.
- **Live calls**: about 1,050 calls in one session, about 700 on `gpt-oss-120b` and 350 on Qwen, which has its own quota.
- **Out of scope**: other models, other cues, the reflection arm, and any change to prompts, renderer or scoring.
