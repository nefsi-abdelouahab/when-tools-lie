# Instructions for coding agents

These instructions cover the whole repository.

## Current scope

The owner approved the offline-simulation implementation. Keep model-provider calls and further implementation outside the approved change until explicitly requested. Preserve existing project files and tests.

## OpenSpec review gate

Before implementing any OpenSpec change, present its proposal, design, specifications and tasks to the owner for review. Wait for the owner to explicitly approve implementation of that change. Creating or validating specifications does not grant approval. If approval is pending, do not edit implementation code, run implementation tests or experiments, or continue apply tasks. Preserve existing work and report its status.

The owner approved implementation of offline-simulation. Other changes still require explicit approval before implementation.
## Before making changes

Read [README](README.md), [the protocol](docs/PROJECT.md) and [the roadmap](ROADMAP.md). Check Git status and preserve unrelated work. Keep the Arabic and English protocols aligned. State which work is planned and which has been verified.

## Research rules for later phases

- Use simulated actions only. Keep hidden prices, fault and cue labels and condition identifiers out of model inputs. Study 2 discloses the fault model, the stated error rate and the verification fee, as the protocol specifies.
- Reuse identical cases across strategies. Separate scripted controls from model measurements.
- Keep credentials and private logs out of Git. Request explicit approval for paid runs or publication.
- Record model settings, seeds and failure counts. Never invent results or silently drop failed attempts.

## Documentation checks

Verify relative links, UTF-8 Arabic text and the directory list. Ensure roadmap checkboxes match the repository contents. Report any checks that could not be completed.
