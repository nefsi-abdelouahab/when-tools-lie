## 1. Case validity

- [x] 1.1 Constrain arithmetic totals, randomly choose feasible signs and record the sign; fail if neither sign fits.
- [x] 1.2 Cover feasible range sides with strictly positive base fares and record unavailable cells.
- [x] 1.3 Add independent clean controls, matched stale ages and positions, separate edge and near-expiry decoys and reject conflicting options.
- [x] 1.4 Add bounded harm-stratified sampling, excluding ties and recording their counts separately.
- [x] 1.5 Record master and case seeds, generator version and sampling exclusions.

## 2. Evaluation

- [x] 2.1 Require explicit choices, count invalid_response and separate scripted decisions; leave failed cost and regret undefined.
- [x] 2.2 Round fees to whole dinars, remove the 10 DZD fee floor and retain a 20 DZD loss threshold; generate six ratios from the same fares and truth and record actual ratios and exclusions.
- [x] 2.3 Add Study 2 batches, realized cost and regret against the optimal policy.
- [x] 2.4 Add stratum-aware summaries and separate stale caution rates.

## 3. Verification

- [x] 3.1 Add multi-seed regression tests for in-range arithmetic, shared six-ratio cases, clean independence from harm requests and invalid_response.
- [x] 3.2 Test ties, infeasible cells, fee rounding and scripted controls; run the suite and OpenSpec validation, then align English and Arabic protocols and roadmap. Change «أقل من 300 دج» in docs/PROJECT.ar.md to «300 دج أو أقل» and keep the English “within 300 DZD” inclusive.

## 4. Review fixes

- [ ] 4.1 Cover both range sides in mixed batches and record the unavailable cell.
- [ ] 4.2 Apply per-case attempt budgets and retain aggregate counts.
- [ ] 4.3 Score judgments independently of choice validity.
- [ ] 4.4 Make the rule checker avoid out-of-range fares.
- [ ] 4.5 Add the random-choice reference and align protocols and roadmap.
