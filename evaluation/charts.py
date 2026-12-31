"""Draw docs/eval/*.png from docs/eval/results.json."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent.parent / "docs" / "eval"
R = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
INK, GREY, GRID = "#191919", "#666666", "#e6e6e6"
MODELS = [("gp", "Taste model", "#257de0"), ("average", "Averaged vector", "#f47230"), ("nearest", "Nearest liked piece", "#00b894")]
STEPS = [8, 16, 32, 64]
plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": INK, "axes.labelcolor": GREY,
                     "xtick.color": GREY, "ytick.color": GREY, "axes.edgecolor": GRID, "figure.facecolor": "white"})


def frame(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.set_xscale("log", base=2)
    ax.set_xticks(STEPS, STEPS)
    ax.minorticks_off()
    ax.set_xlabel("Likes and dislikes given")


def main():
    two = R["two tastes"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    for ax, key, title, top in ((axes[0], "match", "Fits either taste", 60), (axes[1], "less", "Fits the less-served taste", 20)):
        for m, name, colour in MODELS:
            y = [100 * two[m][str(k)][key][0] for k in STEPS]
            ax.plot(STEPS, y, color=colour, lw=2, marker="o", ms=8, mec="white", mew=2, label=name, solid_capstyle="round")
        frame(ax)
        ax.set_ylim(0, top)
        ax.set_yticks(range(0, top + 1, top // 4 if top == 20 else 10))
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_title(title, loc="left", fontsize=12, color=INK)
    fig.suptitle("Share of the top 24 recommendations that fit, for simulated shoppers with two tastes", x=0.01, ha="left", fontsize=13, weight="bold")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower left", ncol=3, frameon=False, bbox_to_anchor=(0.005, -0.01))
    fig.tight_layout(rect=(0, 0.07, 1, 0.98))
    fig.savefig(OUT / "accuracy.png", dpi=160)

    fig, ax = plt.subplots(figsize=(8, 4.6))
    d = [[100 * x for x in two["gp minus average"][str(k)]["less"]] for k in STEPS]
    ax.vlines(STEPS, [x[1] for x in d], [x[2] for x in d], color="#257de0", lw=2)
    ax.plot(STEPS, [x[0] for x in d], "o", color="#257de0", ms=9, mec="white", mew=2)
    ax.annotate(f"+{d[-1][0]:.1f}", (64, d[-1][0]), xytext=(9, -4), textcoords="offset points")
    frame(ax)
    ax.axhline(3, color=GREY, lw=1.5, ls=(0, (6, 4)), zorder=1)
    ax.text(7.2, 3.1, "Needed to win: +3 points", color=GREY)
    ax.axhline(0, color="#b5b5b5", lw=1)
    ax.set_xlim(6.8, 80)
    ax.set_ylim(-1, 4)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}" if v else "0")
    ax.set_title("A tie: the taste model's lead on the less-served taste\nstays below the bar set in advance", loc="left", fontsize=13, weight="bold")
    ax.set_ylabel("Lead over the averaged vector (points)")
    fig.text(0.01, 0.01, "Simulated shoppers with two tastes. Lines show 95% intervals.", color=GREY, fontsize=9.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / "verdict.png", dpi=160)


if __name__ == "__main__":
    main()
