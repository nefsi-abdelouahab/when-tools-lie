## 1. Manifest version 2
- [ ] 1.1 Add the version 2 manifest fields `retry_wait_s` and `require_model_match`, and the pre-registered analysis keys from the spec, including the bootstrap seed and resample count. The live check requires them for version 2 only. Test that pilot-1 still loads, replays and analyses unchanged.
- [ ] 1.2 Draft `experiments/eval-1/manifest.json` in mock mode. It keeps the pilot's model, options, settings and versions, and uses seeds 8101/8102/8103, `per_cell` 7, `retries` 3, `retry_wait_s` 30, `require_model_match` true, the limits from the design and the Study 2 agreement criterion. Preview it and check that the limits fit.

## 2. Run guards
- [ ] 2.1 Restrict retries to transport failures (timeouts, connection and DNS errors, HTTP 5xx), wait `retry_wait_s` before each one, and log the retry index. Test that HTTP 4xx, schema rejections and model replies are never retried.
- [ ] 2.2 Implement the model consistency guard: stop the run on a model id mismatch, record the stop event and keep the attempt as budget_stop. Test it with the mock adapter.

## 3. Analysis
- [ ] 3.1 Add the seeded percentile cluster bootstrap: Study 1 resamples clean/fault pairs, Study 2 resamples draws. Test reproducibility and that resampled units are kept whole.
- [ ] 3.2 Add the Study 1 breakdown by cue × strength × harm per arm, and the Study 2 breakdown by loss-to-fee ratio with agreement. Put scripted policies on the same valid tasks alongside, and add first-try failure and retry counts by arm.
- [ ] 3.3 Add the pre-registered evaluation comparisons. Each reports its estimate, bootstrap interval and whether the criterion was met, or states that the data are insufficient.

## 4. Live evaluation after separate approval
- [ ] 4.1 Obtain the owner's approval of the eval-1 manifest, then reserve its seeds and switch it to live mode.
- [ ] 4.2 Run eval-1 live, resuming daily until no attempts remain, and keep every attempt and failure.
- [ ] 4.3 Review coverage and response quality, then rescore every saved record offline.

## 5. Report and documentation
- [ ] 5.1 Write `experiments/eval-1/report.md` from `analyze`: coverage, quality, results, the pre-registered comparisons and limitations.
- [ ] 5.2 Update the roadmap's stage 3, both protocols, the README and AGENTS.md with verified results only, and validate OpenSpec.
