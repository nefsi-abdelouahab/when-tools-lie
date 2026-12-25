# Able to Check, Not Inclined To

**Unprompted Checking and Paid Verification in Tool-Using Agents**

Nefsi Abdelouahab · December 2026 · [Report (PDF)](docs/report/report.pdf) · [LaTeX source](docs/report/report.tex) · [Apache License 2.0](LICENSE)

![Summary animation of the main results](docs/figures/summary.gif)

An agent that acts on tool output cannot know that the output is wrong. It can only notice evidence that an error is likely, or judge that an error would be costly enough to check. This project separates the two in a synthetic task: an agent chooses the cheaper of two flight quotes, and one quote may be faulty.

- **Study 1, detection.** The faulty quote carries a cue that a simple rule always catches: a total that is not the sum of its parts, a fare outside the stated range, or an expired quote. The agent is either asked to look for faults or never told about them.
- **Study 2, paid verification.** The agent may pay a fee to look the prices up again. Each fee is set from the task's expected loss, so checking pays off at exactly half of six loss-to-fee ratios.

Every comparison was fixed in a manifest before its run, on fresh seeds, and negative results are reported alongside positive ones.

## Key findings

| | Result |
|---|---|
| **Asked about faults** | `openai/gpt-oss-120b` flagged 50 % of faulty quotes (58 % with self-reflection), with no false alarm on 140 clean quotes. Reflection added 7.9 points, below the pre-registered 10. |
| **Not asked** | It avoided 1 of 21 harmful arithmetic faults. The rule checker avoided all 21. |
| **Paying to check** | It verified in 36–56 % of tasks at every loss-to-fee ratio, so it agreed with the optimal policy no more often than never verifying (+2.9 points, 95 % CI −3.6 to 9.5). |
| **More reasoning** | At high effort the same model detected every arithmetic fault when asked (48/48), yet still avoided only 2 of 24 when not asked. |
| **Another model** | `qwen3.8-27b` avoided 12 of 24 when not asked (+46 points, the only pre-registered gain met), but ignored the fee just as much. |

**Being able to detect an error and being inclined to look for one are different abilities.** More reasoning bought the first, not the second, and an evaluation that tells the model to look for errors measures only the first.

## Figures

![Detection by cue strength](docs/figures/fig1-detection-by-strength.png)

*Faulty quotes flagged when asked, by cue strength. Arithmetic faults are caught from the middle strength on; out-of-range fares stay hard even though the range is printed in the quote.*

![Verification by loss-to-fee ratio](docs/figures/fig2-verification-by-ratio.png)

*The optimal policy never verifies below a ratio of 1 and always verifies above it. Both models' verification rates are nearly flat.*

![Robustness check](docs/figures/fig3-robustness.png)

*Same arithmetic cases for three settings. High effort lifts detection when asked; only a different model lifts checking when not asked.*

## Related work

Two recent studies report the same pattern in other settings. In [*When Tools Lie: Reliability of Mathematical Agents Under Corrupted Tool Feedback*](https://arxiv.org/abs/2610.08097) (Jegatheesan and Lihinikaduarachchi, MathAI Workshop at NeurIPS 2026), mandatory reflection reached full accuracy under corrupted tool feedback, while an optional verifier was rarely used. [*When Tools Silently Lie: Evaluating and Mitigating Blind Compliance in Tool-Augmented Data Agents*](https://arxiv.org/abs/2609.37153) (Tao and Yin, 2026) measures blind compliance of data agents to silently wrong tool outputs. This project adds an explicit price for the check, compared with an optimal policy, and varies reasoning effort on a fixed model to separate the ability to detect from the inclination to look. The [report](docs/report/report.pdf) also covers Self-Refine, Reflexion, CRITIC and work on self-correction without external feedback.

## Documents

| Document | Contents |
|---|---|
| [Report (PDF)](docs/report/report.pdf) · [LaTeX](docs/report/report.tex) | The full write-up: design, results, worked examples, limitations |
| [Study protocol](docs/PROJECT.md) · [بالعربية](docs/PROJECT.ar.md) | The frozen protocol, in English and Arabic |
| [Pilot](experiments/pilot/report.md) · [Evaluation](experiments/eval-1/report.md) · [Robustness check](experiments/robustness-1/report.md) | One report per run, with coverage, response quality and the pre-registered comparisons |
| [Notebooks](notebooks/) | Executed walkthroughs of the pilot, both studies and the robustness check |
| [Roadmap](ROADMAP.md) · [Agent instructions](AGENTS.md) | Project stages and the rules for working in this repository |

## Tech stack

- **Python 3.10+, standard library only** for the task generators, scorers, scripted policies, model harness, analysis and the 85 tests.
- **Groq API** (OpenAI-compatible, free tier) for the live runs, with strict JSON-schema replies.
- **matplotlib, Jupyter (nbformat, nbclient, ipykernel)** for the figures and notebooks only, pinned in [`requirements-notebooks.txt`](requirements-notebooks.txt).
- **LaTeX** (pdflatex, latexmk) for the report.
- **OpenSpec** for spec-driven, owner-approved changes; every change is archived in [`openspec/`](openspec/).

## Reproduce

Run the tests (no packages and no network needed). In PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

Recompute a run's results from its log. The raw logs, which hold the model replies, stay in `runs/` outside Git:

```powershell
python -m when_tools_lie.agents analyze experiments/eval-1/manifest.json runs/eval-1.jsonl
```

Rebuild the figures and the summary animation:

```powershell
python -m pip install -r requirements-notebooks.txt
python -m when_tools_lie.figures
```

Build the report from `docs/report`:

```powershell
latexmk -pdf report.tex
```

Live runs read Groq keys from a local, git-ignored `.env` (`GROQ_API_KEY_1`, `GROQ_API_KEY_2`, …) and refuse to start unless the manifest is complete and approved. Only the public quote fields are ever sent to a model; case records hold evaluator-only truth.

## Repository layout

| Directory | Contents |
|---|---|
| `src/when_tools_lie/tools/` | Synthetic quotes, cues, controlled faults and the verification tool |
| `src/when_tools_lie/evaluation/` | Hidden truth, optimal policy, scoring and metrics |
| `src/when_tools_lie/agents/` | Prompts, strategies, provider adapters, runner, replay and analysis |
| `src/when_tools_lie/figures.py` | Figures, worked examples and the summary animation, from the logs |
| `experiments/` | Approved run manifests, reserved seeds and run reports |
| `notebooks/` | Executed analysis notebooks |
| `docs/` | Protocols, the report and the figures |
| `tests/` | Reproducibility, isolation and scoring checks |

## Limitations

Synthetic two-flight decisions with rule-detectable cues; one prompt version; two open-weight models on Groq's free tier; small samples in the robustness check (24 harmful faults per setting). Study 2 tells the agent the fault model and the fee. No real reservation was made.

## Contact

- GitHub: [github.com/nefsi-abdelouahab](https://github.com/nefsi-abdelouahab)
- LinkedIn: [linkedin.com/in/nefsi-abdelouahab](https://www.linkedin.com/in/nefsi-abdelouahab)
- Email: [nefsiabdelouahab@gmail.com](mailto:nefsiabdelouahab@gmail.com)

## License

Released under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE).
