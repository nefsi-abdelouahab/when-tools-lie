# Instructions for coding agents

These instructions cover the whole repository.

## Current scope

Maintain the directory structure and documentation only until the owner explicitly requests implementation. Keep placeholder directories empty except for .gitkeep. Do not install dependencies, create environments, add executable examples, run experiments or contact model providers during this phase.

## OpenSpec review gate

Before implementing any OpenSpec change, present its proposal, design, specifications and tasks to the owner for review. Wait for the owner to explicitly approve implementation of that change. Creating or validating specifications does not grant approval. If approval is pending, do not edit implementation code, run implementation tests or experiments, or continue apply tasks. Preserve existing work and report its status.

The current offline-simulation change is paused pending the owner's review and approval.
## Before making changes

Read [README](README.md), [the protocol](docs/PROJECT.md) and [the roadmap](ROADMAP.md). Check Git status and preserve unrelated work. Keep the Arabic and English protocols aligned. State which work is planned and which has been verified.

## Research rules for later phases

- Use simulated actions only. Keep hidden prices, fault and cue labels and condition identifiers out of model inputs. Study 2 discloses the fault model, the stated error rate and the verification fee, as the protocol specifies.
- Reuse identical cases across strategies. Separate scripted controls from model measurements.
- Keep credentials and private logs out of Git. Request explicit approval for paid runs or publication.
- Record model settings, seeds and failure counts. Never invent results or silently drop failed attempts.

## Documentation checks

Verify relative links, UTF-8 Arabic text and the directory list. Ensure roadmap checkboxes match the repository contents. Report any checks that could not be completed.
