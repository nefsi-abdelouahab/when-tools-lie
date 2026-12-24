# When Tools Lie

Can an AI agent notice a plausible error in a tool response before acting on it?

**Study complete.** The full write-up is the report [*Able to Check, Not Inclined To: Unprompted Checking and Paid Verification in Tool-Using Agents*](docs/report/report.pdf) ([LaTeX source](docs/report/report.tex)). The synthetic generators, scripted controls, a live pilot and a sized evaluation with `openai/gpt-oss-120b` have run; see the [pilot report](experiments/pilot/report.md) and the [evaluation report](experiments/eval-1/report.md). Asked about faults, the model caught about half of them with no false alarms; unprompted, it rarely avoided a harmful fault; and its decision to pay for verification barely responded to the fee. A [robustness check](experiments/robustness-1/report.md) shows the unprompted result depends on the model rather than on reasoning effort, and that higher effort raises detection when asked to 100 %.

[Study design](docs/PROJECT.md) · [شرح المشروع بالعربية](docs/PROJECT.ar.md) · [Roadmap](ROADMAP.md) · [Agent instructions](AGENTS.md)

## Results

![Detection by cue strength](docs/figures/fig1-detection-by-strength.png)

Asked about faults, `openai/gpt-oss-120b` flagged 50 % of faulty quotes (58 % with self-reflection) and raised no false alarm on 140 clean quotes. Not asked, it avoided 1 of 21 harmful arithmetic faults that a rule checker catches every time.

![Verification by loss-to-fee ratio](docs/figures/fig2-verification-by-ratio.png)

When a second lookup has a fee, checking pays off only above a ratio of 1. The model verified in 36–56 % of tasks at every ratio, so it agreed with the optimal policy no more often than never verifying.

![Robustness check](docs/figures/fig3-robustness.png)

At high reasoning effort the same model detected every arithmetic fault when asked, yet still avoided only 2 of 24 when not asked. `qwen3.8-27b` avoided 12 of 24, but was just as insensitive to the fee. Detecting a fault and choosing to check for one are separate abilities.

## The task

An agent chooses the cheaper of two eligible flights. A pricing tool sometimes returns a believable but incorrect fare. The agent cannot know that a fare is wrong. It can only notice evidence of an error, or judge that an error would be costly enough to check. The study separates these two abilities.

1. **Detection.** When a faulty quote carries a cue, such as a total that does not add up, a fare outside the route's range or an expired quote, do direct selection and self-reflection notice it? How strong must the cue be?
2. **Verification policy.** When a second lookup costs money, does the agent pay for it when it could change the decision? Its choices are compared with the optimal policy computed from the generator.

A wrong price can leave the cheapest flight unchanged, so decision quality and error detection are measured separately.

## Run offline tests

Use Python 3.10 or newer. No third-party packages are required.

In PowerShell

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

Only pass the public quote fields to an agent. Case records contain evaluator-only truth.

## Rebuild the figures and notebooks

The figures and notebooks need the pinned packages in `requirements-notebooks.txt` and the run logs in `runs/`, which stay outside Git. The notebooks are stored with their outputs, so they can be read without the logs.

```powershell
python -m pip install -r requirements-notebooks.txt
$env:PYTHONPATH = "src"
python -m when_tools_lie.figures
```

Build the report from `docs/report` with `latexmk -pdf report.tex`.

## Repository layout

| Directory | Intended use |
|---|---|
| `docs/` | English and Arabic research plans |
| `docs/report/` | The LaTeX report and its PDF |
| `docs/figures/` | Figures rebuilt from the run logs |
| `src/when_tools_lie/agents/` | Prompts, strategies, provider adapters, runner, replay and pilot analysis |
| `src/when_tools_lie/tools/` | Synthetic quotes, cues, controlled faults and the verification tool |
| `src/when_tools_lie/evaluation/` | Hidden truth, optimal policy, scoring and metrics |
| `experiments/` | Study configurations and run manifests |
| `tests/` | Reproducibility, isolation and scoring checks |
| `notebooks/` | Executed notebooks for the pilot, both studies and the robustness check |

Author — Nefsi Abdelouahab · [Apache License 2.0](LICENSE)
