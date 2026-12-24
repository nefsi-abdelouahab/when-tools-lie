## Why
The evaluation (experiments/eval-1/report.md) and the robustness check (experiments/robustness-1/report.md) are finished. The roadmap's last stage is to communicate them: two figures, two worked examples, one reproducible summary and a LinkedIn draft with its limitations. Nothing is published without the owner's approval.

## What Changes
- Add a figure script that rebuilds every figure offline from the saved logs and the existing analysis, with no network access:
  - Figure 1: detection against cue strength for arithmetic and range faults, direct and reflection arms, with the rule checker for reference (eval-1);
  - Figure 2: verify rate against the loss-to-fee ratio for the model and the scripted policies, with the optimal boundary at 1 (eval-1, plus the Qwen setting of robustness-1);
  - Figure 3: the robustness check's headline, unprompted avoidance against prompted detection for the three settings.
- Add two worked examples taken from eval-1 by a fixed selection rule, not by hand: a harmless fault (the quote is wrong but the cheaper offer stays cheaper) and a ranking reversal (the fault makes the dearer offer look cheaper). Each shows the quote as the model saw it, the hidden truth, and the logged answers.
- Add `docs/RESULTS.md`: one reproducible summary of the pilot, the evaluation and the robustness check, with the commands that regenerate every figure and number.
- Write a LinkedIn draft with its limitations. It is kept out of Git and shown to the owner, and is published only by the owner after approval.

## Capabilities
### New Capabilities
- `results-communication`: covers
  - reproducible figures and examples from logs;
  - the example selection rule;
  - the results summary;
  - the publication gate.

### Modified Capabilities
None.

## Impact
- **Code**: a figure module under `src/when_tools_lie/`, its tests, `docs/figures/`, `docs/RESULTS.md`, and README and roadmap links.
- **Dependency**: matplotlib, for the figure script only. The harness and analysis stay standard-library only.
- **Live calls**: none.
- **Out of scope**: new runs, the Study 2 repeat with an unreliable second source, and publishing.
