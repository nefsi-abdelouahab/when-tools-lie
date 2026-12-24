# When Tools Lie

Can an AI agent notice a plausible error in a tool response before acting on it?

**Evaluation 1 complete.** The synthetic generators, scripted controls, a live pilot and a sized evaluation with `openai/gpt-oss-120b` have run; see the [pilot report](experiments/pilot/report.md) and the [evaluation report](experiments/eval-1/report.md). Asked about faults, the model caught about half of them with no false alarms; unprompted, it rarely avoided a harmful fault; and its decision to pay for verification barely responded to the fee. A [robustness check](experiments/robustness-1/report.md) shows the unprompted result depends on the model rather than on reasoning effort, and that higher effort raises detection when asked to 100 %.

[Study design](docs/PROJECT.md) · [شرح المشروع بالعربية](docs/PROJECT.ar.md) · [Roadmap](ROADMAP.md) · [Agent instructions](AGENTS.md)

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

## Repository layout

| Directory | Intended use |
|---|---|
| `docs/` | English and Arabic research plans |
| `src/when_tools_lie/agents/` | Prompts, strategies, provider adapters, runner, replay and pilot analysis |
| `src/when_tools_lie/tools/` | Synthetic quotes, cues, controlled faults and the verification tool |
| `src/when_tools_lie/evaluation/` | Hidden truth, optimal policy, scoring and metrics |
| `experiments/` | Study configurations and run manifests |
| `tests/` | Reproducibility, isolation and scoring checks |
| `notebooks/` | Analysis and figures |

Author — Nefsi Abdelouahab · [Apache License 2.0](LICENSE)
