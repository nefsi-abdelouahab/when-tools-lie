## Why
The pilot showed the protocol runs end to end, and it gave the variance needed to size the evaluation (experiments/pilot/report.md). The roadmap's next stage is the evaluation itself. It uses the frozen protocol, fresh seeds and a sample large enough for the comparisons that were fixed in advance. It also uses the Study 2 primary outcome the owner chose on 22 December 2026, because mean regret proved too heavy-tailed to size.

## What Changes
- Add an evaluation manifest (`eval-1`). It keeps the pilot's model, prompts, renderer and settings unchanged. It uses new master seeds that the manifest tooling has reserved and checked against the pilot's, `per_cell` 7, and limits sized from the pilot.
- Record the evaluation's analysis criteria before any live call:
  - Study 1: the paired reflection − direct detection comparison, and the unprompted criterion.
  - Study 2: a new primary outcome, agreement between the agent's verification decision and the optimal policy's decision. Mean regret and total cost become secondary.
- Reduce avoidable attrition. The runner gets a bounded retry for transport failures only, with a wait between attempts. A retry is never used for a model reply. The run stops if the provider serves a different model.
- Extend the offline analysis:
  - paired estimates with intervals resampled over whole task IDs;
  - Study 1 breakdowns by cue, strength and harm;
  - Study 2 breakdowns by loss-to-fee ratio, comparing the scripted policies.
- Run the evaluation live after a separate owner approval of the manifest. Write an evaluation report and update the roadmap and both protocols with the verified results.

## Capabilities
### New Capabilities
- `model-evaluation`: covers
  - the frozen evaluation manifest and its pre-registered criteria;
  - transport-retry and model-consistency guards during the run;
  - resampled paired analysis;
  - the evaluation report.

### Modified Capabilities
None. Quote generation, scoring and the pilot harness are reused as they are. The new run guards are opt-in manifest settings, so pilot-1 replays unchanged.

## Impact
- **Code**: `src/when_tools_lie/agents/` (manifest fields, runner retry wait and model check, analysis), tests, `experiments/eval-1/`, `experiments/reserved-seeds.json`, the report and the documentation.
- **Live calls**: about 1,700–2,200 calls on the free-tier Groq key pool, over roughly two to three days.
- **Out of scope**, unless the owner adds them:
  - the Study 2 repeat with an unreliable second source;
  - other models or providers;
  - figures and the LinkedIn draft, which belong to roadmap stage 4.
- **Approvals**: implementing the change and running it live are separate approvals.
