# results-communication Specification

## Purpose
TBD - created by archiving change communication. Update Purpose after archive.
## Requirements
### Requirement: Reproducible figures
The figure command SHALL rebuild every figure from the saved manifests and logs through the existing offline analysis, without network access. Each plotted proportion SHALL carry its Wilson interval and its sample size.

#### Scenario: Rebuild from logs
- **WHEN** the figure command runs with the eval-1 and robustness-1 logs present
- **THEN** it writes figures 1–3 to `docs/figures/`, and the plotted values equal those in the reports

#### Scenario: Missing log
- **WHEN** a log the figure needs is absent
- **THEN** the command names the missing file and writes no partial figure

### Requirement: Unreliable results are not plotted
A result that a pre-registered rule marks unreliable SHALL NOT be plotted as a finding. The figure SHALL say that it was left out and why.

#### Scenario: High-effort Study 2
- **WHEN** figure 2 is built
- **THEN** gpt-oss-120b at high effort is absent, and a footnote cites the 15 % invalid rule

### Requirement: Examples chosen by a fixed rule
The worked examples SHALL be selected by the rule recorded in the design, not by hand. Each SHALL show only what the model saw as the input, and the hidden truth separately.

#### Scenario: Deterministic selection
- **WHEN** the selection runs twice on the same log
- **THEN** it returns the same harmless-fault case and the same ranking-reversal case

### Requirement: Notebooks and LaTeX report
The notebooks SHALL use the same analysis and figure functions as the figure command, and SHALL be saved executed. The LaTeX report SHALL build with `latexmk -pdf` from the committed figures. Every number in it SHALL come from the three experiment reports. It SHALL cite both related papers.

#### Scenario: Report build
- **WHEN** `latexmk -pdf report.tex` runs in `docs/report/`
- **THEN** it builds without undefined references, and the figures it includes exist in `docs/figures/`

### Requirement: Publication gate
The LinkedIn draft SHALL NOT be committed or published by an agent. It SHALL be shown to the owner, who decides whether and where to publish.

#### Scenario: Draft handling
- **WHEN** the draft is written
- **THEN** it exists outside the repository and the agent reports where it is

