## 1. Manifest and plan
- [x] 1.1 Add manifest version 3: `scope` and `seed_group` fields omitted from the identity at their defaults, pre-registration keys for live gating, and group-aware seed checks and reservation.
- [x] 1.2 Apply the scope in the case plan and attempt order without moving any in-scope case.
- [x] 1.3 Write the three robustness-1 manifests (low, high, qwen) in mock mode with seeds 9101–9103.

## 2. Analysis
- [x] 2.1 Add the cross-run paired comparison, bootstrap p-values and the Holm rule, with a CLI command.
- [x] 2.2 Tests: earlier identities and plans unchanged, scope selection, seed group checks, cross-run comparison and Holm; then a full mock run of each manifest.

## 3. Live run after separate approval
- [x] 3.1 Obtain the owner's approval of the three manifests, then reserve the group's seeds and switch them to live mode.
- [x] 3.2 Smoke-test each setting with 2–3 calls: token use at high effort and whether Qwen reasons.
- [ ] 3.3 Run the three settings live, M1 then M2 with M3 alongside, keeping every attempt and failure.

## 4. Report
- [ ] 4.1 Write `experiments/robustness-1/report.md` from the analysis and update the roadmap, both protocols, the README and AGENTS.md with verified results; validate OpenSpec.
