# Instructions for coding agents

These instructions cover the whole repository.

## Current scope

The offline-simulation and fix-simulation-validity changes are archived. The owner approved the offline implementation of model-pilot (tasks 1 and 2). The owner approved the live manifest and the pilot has run (tasks 3 and 4 complete; see experiments/pilot/report.md). No further live run may start without a newly approved manifest, and evaluation needs fresh, unreserved seeds. Preserve existing work.

## OpenSpec review gate

The owner explicitly approved the offline implementation of model-pilot after reviewing its proposal, design, specifications and tasks. Other OpenSpec changes require explicit owner approval before implementation. Creating or validating specifications does not grant approval.

## Before making changes

Read [README](README.md), [the protocol](docs/PROJECT.md) and [the roadmap](ROADMAP.md). Check Git status and preserve unrelated work. Keep the Arabic and English protocols aligned. State which work is planned and which has been verified.

## Research rules for later phases

- Use simulated actions only. Keep hidden prices, fault and cue labels and condition identifiers out of model inputs. Study 2 discloses the fault model, the stated error rate and the verification fee, as the protocol specifies.
- Reuse identical cases across strategies. Separate scripted controls from model measurements.
- Keep credentials and private logs out of Git. Request explicit approval for paid runs or publication.
- Record model settings, seeds and failure counts. Never invent results or silently drop failed attempts.

## Documentation checks

Verify relative links, UTF-8 Arabic text and the directory list. Ensure roadmap checkboxes match the repository contents. Report any checks that could not be completed.
