## Context
Every result is already computed by the offline analysis (`analyze`, `compare`) from git-ignored logs under `runs/`. The repository has no plotting code. matplotlib 3.10 is installed locally but is not a declared dependency.

## Goals / Non-Goals
**Goals:**
- Figures and examples that anyone with the logs can rebuild byte for byte from one command, using the numbers the reports already state.
- Plain, honest visuals: intervals shown, small samples labelled, nothing chosen by hand.

**Non-Goals:**
- New analyses, new runs or new claims beyond the three reports.
- Publishing. The owner posts.

## Decisions
- **One command.** `python -m when_tools_lie.figures` reads the manifests and logs, calls the existing analysis functions, and writes SVG and PNG files to `docs/figures/`. Figures are committed, so readers without the logs can see them. Logs stay out of Git.
- **matplotlib, imported only in the figure module.** It is optional for everything else. If it is missing, the module says how to install it. The harness keeps no third-party dependency.
- **Figure 1, detection by strength.** Lines for direct and reflection at arithmetic strengths 1–3 and range strengths 1–3, each point with its Wilson interval and its n. The rule checker is a reference line. Stale cues are excluded, because the protocol scores them by caution, not detection.
- **Figure 2, verification against the fee.** The x axis is the loss-to-fee ratio on a log scale (0.25 to 4). Lines show the eval-1 model's verify rate with Wilson intervals, robustness-1 Qwen, and the optimal policy as a step at 1. gpt-oss-120b at high effort is not plotted: under the pre-registered rule its Study 2 result is unreliable. A footnote says so.
- **Figure 3, robustness headline.** Paired bars for each setting: unprompted harmful arithmetic faults avoided, and prompted detection, with Wilson intervals.
- **Example selection rule, fixed before looking.** From eval-1, the first case in case-key order that is an arithmetic fault at strength 2, faulty and valid in all three arms, and either harmless (harmful = false) or a ranking reversal (harmful = true). The example shows the rendered public quote, the hidden true prices, and each arm's logged choice and flag.
- **Notebooks** `notebooks/01_pilot.ipynb` to `04_robustness.ipynb` explain each stage. They load the manifests and logs, show the tables from the existing analysis, and draw the figures through the figure module, so the notebooks and the command cannot disagree. They are executed with their outputs saved, because the logs are not in Git.
- **The LaTeX report** follows the owner's classical-world-model report: `article`, 11 pt, A4, the same packages and a `\fig` macro. It is shorter, about 8–10 pages, in English, and is built with `latexmk -pdf`. Its related work positions the study against Jegatheesan and Lihinikaduarachchi (arXiv:2610.08097) and Tao and Yin (arXiv:2609.37153). Both find that agents rarely verify unless required to. Neither studies a paid verification decision, or reasoning effort separately from the willingness to check.
- **LinkedIn draft** is written to the scratch area, not the repository, and shown in the chat. If the repository is public, a committed draft would already be a publication.

## Risks / Trade-offs
- **Figures can overstate small samples** → every point shows its interval and n, and per-strength panels say "7 cases per cell".
- **A post invites overclaiming** → the draft names one model family, synthetic decisions, the free tier, and the robustness check's split result in plain words.
- **matplotlib output can vary across versions** → the version is recorded in the figure metadata. Tests check the data passed to the plots, not pixels.
