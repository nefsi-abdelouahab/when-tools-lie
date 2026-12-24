# Instructions for coding agents

These instructions cover the whole repository.

## Current scope

The offline-simulation, fix-simulation-validity, model-pilot, evaluation and robustness-1 changes are archived; the pilot ran on an owner-approved live manifest and is reported in experiments/pilot/report.md. For evaluation the owner chose agreement with the optimal verification decision as the Study 2 primary outcome. The owner approved its offline implementation (tasks 1–3) and never-verify as the Study 2 comparator. The owner approved the eval-1 manifest; its seeds 8101–8103 are reserved and it has run live, reported in experiments/eval-1/report.md. The evaluation change is archived; its requirements live in openspec/specs/model-evaluation. The robustness-1 check (owner request, 24 Dec 2026) is archived: three version 3 manifests (gpt-oss-120b low and high, qwen3.8-27b high) share seed group robustness-1; the owner approved them for a live run on 24 Dec 2026 with a 7,300-token cap and a 15 % Study 2 invalid rule; their seeds 9101–9103 are reserved, they have run, and the results are in experiments/robustness-1/report.md. The communication change (stage 4, approved 24 Dec 2026) is archived; its requirements live in openspec/specs/results-communication. It added the figures, notebooks, the LaTeX report docs/report/report.tex titled "Able to Check, Not Inclined To" and the Apache 2.0 licence; the LinkedIn draft stays outside the repository until the owner approves publication. No further live run may start without a newly approved manifest, and evaluation needs fresh, unreserved seeds. Preserve existing work.

## OpenSpec review gate

OpenSpec changes require explicit owner approval before implementation. Creating or validating specifications does not grant approval.

## Before making changes

Read [README](README.md), [the protocol](docs/PROJECT.md) and [the roadmap](ROADMAP.md). Check Git status and preserve unrelated work. Keep the Arabic and English protocols aligned. State which work is planned and which has been verified.

## Research rules for later phases

- Use simulated actions only. Keep hidden prices, fault and cue labels and condition identifiers out of model inputs. Study 2 discloses the fault model, the stated error rate and the verification fee, as the protocol specifies.
- Reuse identical cases across strategies. Separate scripted controls from model measurements.
- Keep credentials and private logs out of Git. Request explicit approval for paid runs or publication.
- Record model settings, seeds and failure counts. Never invent results or silently drop failed attempts.

## Documentation checks

Verify relative links, UTF-8 Arabic text and the directory list. Ensure roadmap checkboxes match the repository contents. Report any checks that could not be completed.
