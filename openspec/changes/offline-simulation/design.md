## Context
The study protocol defines synthetic flight quotes and two separate questions. No implementation exists yet.

## Goals / Non-Goals
Goals are deterministic cases, exact conditional loss, isolated truth and reproducible scoring. Model calls, real bookings and unreliable secondary sources are outside this change.

## Decisions
Use Python standard-library dataclasses, random.Random with explicit seeds and unittest. Separate public quote objects from evaluator-only records. Generate all cases once and reuse them across policies. Sample true fares uniformly without replacement from the 100-unit grid. Study 1 uses explicit cue and harm strata with clean decoys and matched stale examples. For Study 2 enumerate the joint distribution of true pairs, replaced position and replacement, aggregating by visible ordered quote. Compute posterior expected loss from that table and the stated fault probability. Derive fees only from visible quotes and the stated rate. Handle p=0 separately. Record the generator version and seed. Use stable ordering for ties.

## Risks / Trade-offs
Stratification changes the sample distribution. Report strata and distinguish designed samples from natural fault rates. Keep the enumeration cache keyed by the fault rate and grid. Use scripted baselines to check scoring.

## Migration Plan
Run unittest discovery from the repository root with PYTHONPATH=src. No data migration is needed.

## Open Questions
Model settings and evaluation sample sizes remain for the pilot.
