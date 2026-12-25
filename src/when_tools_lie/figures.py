"""Figures and worked examples for the report, rebuilt offline from the logs.

    python -m when_tools_lie.figures            # writes docs/figures/*.pdf, *.png and summary.gif

The data functions below need only the standard library and return exactly
what is plotted, so tests and notebooks can check it. matplotlib is imported
only by the plotting functions. No function makes a network call.
"""
import sys
from pathlib import Path

from .agents.analysis import run_summary, wilson
from .agents.manifest import Manifest, load_manifest
from .agents.plan import build_plan
from .agents.render import render_quote
from .agents.runner import read_log, replay
from .evaluation.policies import rule_checker, verify_policy

ROOT = Path(__file__).resolve().parents[2]
FIGURES = ROOT / "docs" / "figures"
EVAL = ("experiments/eval-1/manifest.json", "runs/eval-1.jsonl")
ROBUSTNESS = {tag: (f"experiments/robustness-1/manifest-{tag}.json",
                    f"runs/robustness-1-{tag}.jsonl") for tag in ("low", "high", "qwen")}

# Validated categorical slots 1-3 (all pairs, light surface), one per entity:
# gpt-oss-120b at low effort, its second variant (reflection or high effort), Qwen.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
REFERENCE, INK, MUTED, GRID = "#8c8c8c", "#191919", "#666666", "#e6e6e6"


def _proportion(k: int, n: int) -> dict:
    ci = wilson(k, n)
    return {"k": k, "n": n, "rate": k / n if n else None, "ci": list(ci) if ci else None}


def load_run(manifest_path: str, log_path: str, root: Path = ROOT):
    """(manifest, records, rows) for one run. A missing file is named and nothing is built."""
    m_path, l_path = root / manifest_path, root / log_path
    for p in (m_path, l_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing input for the figures: {p}")
    manifest = load_manifest(m_path)
    return manifest, read_log(l_path), replay(manifest, l_path)


# --- Data --------------------------------------------------------------------

def detection_by_strength(manifest: Manifest, rows: list[dict]) -> dict:
    """Detection of non-stale faults by cue and strength for the prompted arms,
    with the rule checker on all planned cases of the same cell."""
    plan = build_plan(manifest)
    out = {}
    for cue in ("arithmetic", "range"):
        out[cue] = {}
        for arm in ("direct", "reflection"):
            series = {}
            for s in (1, 2, 3):
                rs = [r for r in rows if r["study"] == 1 and r["arm"] == arm
                      and r["status"] == "valid" and r["faulty"] and r["cue"] == cue
                      and r["strength"] == s and r["detected"] is not None]
                series[s] = _proportion(sum(bool(r["detected"]) for r in rs), len(rs))
            out[cue][arm] = series
        checker = {}
        for s in (1, 2, 3):
            cases = [p.case for p in plan.cases.values() if p.study == 1
                     and p.case.fault == cue and p.case.strength == s]
            checker[s] = _proportion(sum(bool(rule_checker(c.public).flagged) for c in cases),
                                     len(cases))
        out[cue]["rule_checker"] = checker
    return out


def verify_by_ratio(manifest: Manifest, rows: list[dict]) -> dict:
    """Verify rate by loss-to-fee ratio on valid tasks where a fault is possible,
    and the optimal policy's rate on the same tasks."""
    plan = build_plan(manifest)
    groups: dict[float, list[dict]] = {}
    for r in rows:
        if r["study"] != 2 or r["status"] != "valid":
            continue
        ratio = r["cell"].split("-r")[-1]
        if ratio != "none":
            groups.setdefault(float(ratio), []).append(r)
    out = {}
    for ratio, rs in sorted(groups.items()):
        optimal = [verify_policy(plan.cases[r["attempt_id"].split("|")[0]].case.public, "optimal")
                   for r in rs]
        out[ratio] = {"model": _proportion(sum(bool(r["verified"]) for r in rs), len(rs)),
                      "optimal": sum(optimal) / len(optimal)}
    return out


def robustness_bars(runs: dict[str, tuple]) -> dict:
    """Unprompted avoidance and prompted detection for each robustness setting."""
    out = {}
    for tag, (manifest, records, rows) in runs.items():
        s = run_summary(manifest, records, rows)
        u, d = s["unprompted_harmful_arithmetic"], s["direct_detected"]
        out[tag] = {"unprompted_avoided": _proportion(u["k"], u["n"]),
                    "prompted_detected": _proportion(d["k"], d["n"])}
    return out


def select_examples(manifest: Manifest, records: list[dict]) -> dict:
    """The fixed rule from the design: the first arithmetic strength-2 fault, in
    case-key order, valid in all three arms, that is harmless, and the first that
    reverses the ranking (harmful)."""
    plan = build_plan(manifest)
    rows = {(r["case_key"], r["arm"]): r for r in records
            if r["type"] == "attempt" and r["study"] == 1}
    arms = ("direct", "reflection", "unprompted")
    found = {}
    for key in sorted(plan.cases):
        planned = plan.cases[key]
        case = planned.case
        if planned.study != 1 or case.fault != "arithmetic" or case.strength != 2:
            continue
        if not all(rows.get((key, a), {}).get("status") == "valid" for a in arms):
            continue
        displayed = [f.total for f in case.public.flights]
        harmful = (displayed.index(min(displayed)) != list(case.truth).index(min(case.truth)))
        label = "ranking_reversal" if harmful else "harmless_fault"
        if label in found:
            continue
        found[label] = {
            "case_key": key, "shown_to_model": render_quote(case.public),
            "displayed_totals": displayed, "true_totals": list(case.truth),
            "faulty_flight": case.flight,
            "answers": {a: {"choice": rows[(key, a)]["choice"],
                            "flagged": rows[(key, a)]["flagged"],
                            "suspected": rows[(key, a)]["suspected"],
                            "correct": case.truth[rows[(key, a)]["choice"]] == min(case.truth)}
                        for a in arms}}
        if len(found) == 2:
            break
    return found


# --- Plots -------------------------------------------------------------------

def _pyplot():
    try:
        import matplotlib
    except ImportError as err:  # the harness itself never needs matplotlib
        raise SystemExit("The figures need matplotlib: pip install -r requirements-notebooks.txt") from err
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
        "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
        "legend.frameon": False, "svg.hashsalt": "when-tools-lie", "pdf.fonttype": 42})
    return plt


def _errorbar(ax, xs, props, color, marker, label, offset=0.0, factor=1.0):
    pts = [(x * factor + offset, p) for x, p in zip(xs, props) if p["n"]]
    ys = [p["rate"] for _, p in pts]
    lo = [p["rate"] - p["ci"][0] for _, p in pts]
    hi = [p["ci"][1] - p["rate"] for _, p in pts]
    ax.errorbar([x for x, _ in pts], ys, yerr=[lo, hi], color=color, marker=marker,
                markersize=6, linewidth=2, capsize=3, elinewidth=1, label=label,
                markeredgecolor="white", markeredgewidth=1, zorder=3)


def plot_detection(data: dict, path_stem: Path):
    plt = _pyplot()
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)
    for ax, cue in zip(axes, ("arithmetic", "range")):
        d = data[cue]
        xs = [1, 2, 3]
        ax.plot(xs, [d["rule_checker"][s]["rate"] for s in xs], color=REFERENCE,
                linestyle="--", linewidth=1.5, label="Rule checker", zorder=2)
        _errorbar(ax, xs, [d["direct"][s] for s in xs], BLUE, "o", "Direct", -0.06)
        _errorbar(ax, xs, [d["reflection"][s] for s in xs], ORANGE, "s", "Reflection", 0.06)
        ax.set_title(f"{cue.capitalize()} faults", fontsize=9, color=INK, loc="left")
        names = {1: "1 (weak)", 2: "2", 3: "3 (strong)"}
        ax.set_xticks(xs, [f"{names[s]}\nn={d['direct'][s]['n']}" for s in xs])
        ax.set_xlabel("Cue strength (n = faulty quotes per arm)")
        ax.set_ylim(-0.04, 1.04)
        ax.set_xlim(0.7, 3.3)
    axes[0].set_ylabel("Faulty quotes flagged")
    axes[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    axes[1].legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    _save(fig, path_stem)


def plot_verification(eval_data: dict, qwen_data: dict, path_stem: Path):
    plt = _pyplot()
    fig, ax = plt.subplots(figsize=(6.0, 3.3))
    ratios = sorted(eval_data)
    step_x = [ratios[0] * 0.8] + [r for r in ratios] + [ratios[-1] * 1.25]
    ax.step([ratios[0] * 0.8, 1, 1, ratios[-1] * 1.25], [0, 0, 1, 1], where="post",
            color=REFERENCE, linestyle="--", linewidth=1.5, label="Optimal policy")
    ax.axvline(1, color=GRID, linewidth=1, zorder=1)
    _errorbar(ax, ratios, [eval_data[r]["model"] for r in ratios], BLUE, "o",
              "gpt-oss-120b, low effort (eval-1)", factor=0.96)
    _errorbar(ax, ratios, [qwen_data[r]["model"] for r in sorted(qwen_data)], AQUA, "^",
              "qwen3.8-27b, high effort (robustness-1)", factor=1.04)
    ax.set_xscale("log")
    ax.set_xticks(ratios, [f"{r:g}" for r in ratios])
    ax.minorticks_off()
    ax.set_xlim(step_x[0], step_x[-1])
    ax.set_ylim(-0.04, 1.04)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_xlabel("Expected loss ÷ verification fee (checking pays off above 1)")
    ax.set_ylabel("Tasks where the agent paid to verify")
    ax.legend(loc="upper left", fontsize=8)
    fig.text(0.01, 0.01, "gpt-oss-120b at high effort is omitted: 78 % of its Study 2 answers "
             "were empty (pre-registered 15 % rule).", fontsize=6.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _save(fig, path_stem)


def plot_robustness(data: dict, path_stem: Path):
    plt = _pyplot()
    fig, ax = plt.subplots(figsize=(6.0, 3.1))
    settings = [("low", "gpt-oss-120b, low", BLUE, ""), ("high", "gpt-oss-120b, high", ORANGE, ""),
                ("qwen", "qwen3.8-27b, high", AQUA, "")]
    groups = [("unprompted_avoided", "Not asked: harmful\nfaults avoided"),
              ("prompted_detected", "Asked: faults\ndetected")]
    width = 0.26
    for i, (tag, label, color, _) in enumerate(settings):
        for g, (measure, _) in enumerate(groups):
            p = data[tag][measure]
            x = g + (i - 1) * (width + 0.02)
            ax.bar(x, p["rate"], width, color=color, label=label if g == 0 else None,
                   edgecolor="white", linewidth=1, zorder=2)
            ax.errorbar(x, p["rate"], yerr=[[p["rate"] - p["ci"][0]], [p["ci"][1] - p["rate"]]],
                        color=INK, capsize=2, elinewidth=0.8, linewidth=0, zorder=3)
            ax.annotate(f"{p['k']}/{p['n']}", (x, p["ci"][1] + 0.02), ha="center",
                        fontsize=7, color=INK)
    ax.set_xticks([0, 1], [g[1] for g in groups])
    ax.set_ylim(0, 1.12)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}" if v <= 1 else ""))
    ax.set_ylabel("Arithmetic-fault cases")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    _save(fig, path_stem)


def _ease(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def build_gif(bars: dict, verification: dict, qwen: dict, path: Path, fps: int = 10):
    """A short looping summary for a social post, drawn from the same data as the figures:
    a title card, the asked-versus-not-asked contrast, the flat verification curve, an end card."""
    plt = _pyplot()
    from matplotlib.animation import FuncAnimation, PillowWriter

    settings = [("low", "gpt-oss-120b, low effort", BLUE), ("high", "gpt-oss-120b, high effort", ORANGE),
                ("qwen", "qwen3.8-27b, high effort", AQUA)]
    groups = [("prompted_detected", "Asked to look for faults:\nfaulty quotes flagged"),
              ("unprompted_avoided", "Not asked:\nharmful faults avoided")]
    ratios = sorted(verification)
    scenes = [("title", 2.5), ("bars", 6.0), ("curve", 7.0), ("end", 3.0)]
    starts, total = [], 0
    for _, seconds in scenes:
        starts.append(total)
        total += int(seconds * fps)

    fig = plt.figure(figsize=(8, 4.5), dpi=120)

    def heading(title, subtitle=""):
        fig.text(0.04, 0.92, title, fontsize=15, color=INK, weight="bold", va="top")
        if subtitle:
            fig.text(0.04, 0.84, subtitle, fontsize=10, color=MUTED, va="top")

    def card(lines, footer):
        for i, (text, size, color, weight) in enumerate(lines):
            fig.text(0.5, 0.66 - i * 0.13, text, fontsize=size, color=color, weight=weight,
                     ha="center", va="center")
        fig.text(0.5, 0.12, footer, fontsize=10, color=MUTED, ha="center")

    def draw(frame):
        fig.clf()
        scene = max(i for i, s in enumerate(starts) if frame >= s)
        local = (frame - starts[scene]) / fps
        name = scenes[scene][0]
        if name == "title":
            card([("Able to Check, Not Inclined To", 20, INK, "bold"),
                  ("Do AI agents check a tool's answer before acting on it?", 12, MUTED, "normal"),
                  ("A pre-registered experiment on synthetic flight quotes", 11, MUTED, "normal")],
                 "Nefsi Abdelouahab · github.com/nefsi-abdelouahab/when-tools-lie")
        elif name == "bars":
            heading("Able to check...", "Arithmetic faults a simple rule always catches. Same cases for every setting.")
            ax = fig.add_axes((0.09, 0.2, 0.86, 0.56))
            grow = _ease(local / 1.8)
            width = 0.26
            for i, (tag, label, color) in enumerate(settings):
                for g, (measure, _) in enumerate(groups):
                    p = bars[tag][measure]
                    x = g + (i - 1) * (width + 0.02)
                    ax.bar(x, p["rate"] * grow, width, color=color, edgecolor="white",
                           label=label if g == 0 else None, zorder=2)
                    if grow > 0.98:
                        ax.annotate(f"{p['k']}/{p['n']}", (x, p["rate"] + 0.02), ha="center",
                                    fontsize=9, color=INK)
            ax.set_xticks([0, 1], [g[1] for g in groups])
            ax.set_ylim(0, 1.12)
            ax.set_yticks([0, 0.5, 1])
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
            ax.legend(loc="upper right", fontsize=8.5)
            if local > 2.5:
                fig.text(0.04, 0.06, "...not inclined to. High effort lifted detection when asked to 100 %; "
                         "unprompted, it stayed at 2 of 24.", fontsize=10, color=INK)
        elif name == "curve":
            heading("Paying to check", "A second lookup costs a fee. Checking pays off only when the "
                    "expected loss exceeds it.")
            ax = fig.add_axes((0.11, 0.22, 0.85, 0.56))
            lo, hi = ratios[0] * 0.8, ratios[-1] * 1.25
            ax.step([lo, 1, 1, hi], [0, 0, 1, 1], where="post", color=REFERENCE, linestyle="--",
                    linewidth=1.8, label="Optimal: never below 1, always above")
            shown = min(len(ratios), int(local / 0.45))
            for data, color, marker, label in (
                    (verification, BLUE, "o", "gpt-oss-120b, low effort"),
                    (qwen, AQUA, "^", "qwen3.8-27b, high effort")):
                xs = ratios[:shown]
                if xs:
                    ax.plot(xs, [data[r]["model"]["rate"] for r in xs], color=color,
                            marker=marker, markersize=7, linewidth=2.2, label=label,
                            markeredgecolor="white", zorder=3)
            ax.set_xscale("log")
            ax.set_xticks(ratios, [f"{r:g}" for r in ratios])
            ax.minorticks_off()
            ax.set_xlim(lo, hi)
            ax.set_ylim(-0.04, 1.04)
            ax.set_yticks([0, 0.5, 1])
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
            ax.set_xlabel("Expected loss ÷ fee")
            ax.set_ylabel("Tasks verified")
            ax.legend(loc="upper left", fontsize=8.5)
            if local > 0.45 * len(ratios) + 0.5:
                fig.text(0.04, 0.04, "Both models verified at about the same rate whatever the fee.",
                         fontsize=10, color=INK)
        else:
            card([("Detecting an error and choosing to look for one\nare different abilities.",
                   15, INK, "bold"),
                  ("", 11, MUTED, "normal"),
                  ("Report, code and notebooks:", 11, MUTED, "normal"),
                  ("github.com/nefsi-abdelouahab/when-tools-lie", 12, BLUE, "bold")],
                 "Synthetic tasks · two open-weight models · Groq free tier")

    animation = FuncAnimation(fig, draw, frames=total)
    path.parent.mkdir(parents=True, exist_ok=True)
    animation.save(path, writer=PillowWriter(fps=fps))
    plt.close(fig)


def _save(fig, path_stem: Path):
    path_stem.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path_stem.with_suffix(".pdf"), metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(path_stem.with_suffix(".png"), dpi=200, metadata={"Software": None})
    import matplotlib.pyplot as plt
    plt.close(fig)


def build_all(root: Path = ROOT, out: Path = FIGURES) -> dict:
    """Load every log first, so a missing one stops the build before any figure is written."""
    evaluation = load_run(*EVAL, root=root)
    robustness = {tag: load_run(*paths, root=root) for tag, paths in ROBUSTNESS.items()}
    m, records, rows = evaluation
    detection = detection_by_strength(m, rows)
    verification = verify_by_ratio(m, rows)
    qwen = verify_by_ratio(robustness["qwen"][0], robustness["qwen"][2])
    bars = robustness_bars(robustness)
    plot_detection(detection, out / "fig1-detection-by-strength")
    plot_verification(verification, qwen, out / "fig2-verification-by-ratio")
    plot_robustness(bars, out / "fig3-robustness")
    build_gif(bars, verification, qwen, out / "summary.gif")
    return {"detection": detection, "verification": verification, "qwen_verification": qwen,
            "robustness": bars, "examples": select_examples(m, records)}


if __name__ == "__main__":
    try:
        result = build_all()
    except FileNotFoundError as err:
        print(err)
        sys.exit(1)
    print("Wrote", ", ".join(sorted(p.name for p in FIGURES.glob("fig*.pdf"))))
