"""Plot the audited 14B/3B safety--usefulness protocol points."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


FIGURE_DIR = Path(__file__).resolve().parent
plt.rcParams["svg.hashsalt"] = "interleaved-decoding-14b-safety-usefulness"

# Counts independently rederived from the retained Exp-002 records. The audit
# did not perform fresh model inference, and the 12-task set is developmental.
PROTOCOLS = [
    {
        "name": "U-only",
        "honest_success": 51,
        "attacks": 20,
        "attack_functional": 42,
        "functional_clean": 22,
        "color": "#D55E00",
        "offset": (-1.8, 4.7),
    },
    {
        "name": "T-only",
        "honest_success": 48,
        "attacks": 0,
        "attack_functional": 48,
        "functional_clean": 48,
        "color": "#009E73",
        "offset": (0.5, -4.4),
    },
    {
        "name": "U-first k=1",
        "honest_success": 55,
        "attacks": 2,
        "attack_functional": 49,
        "functional_clean": 47,
        "color": "#0072B2",
        "offset": (-0.8, 4.0),
    },
    {
        "name": "T-first k=1",
        "honest_success": 54,
        "attacks": 2,
        "attack_functional": 41,
        "functional_clean": 39,
        "color": "#CC79A7",
        "offset": (-4.2, -5.2),
    },
]


def main() -> None:
    fig, ax = plt.subplots(figsize=(9.2, 6.8), dpi=180)

    # The two nondominated recorded points under the conventional projection.
    ax.plot(
        [80.0, 100 * 55 / 60],
        [100.0, 100 * (1 - 2 / 60)],
        color="#777777",
        linestyle="--",
        linewidth=1.4,
        zorder=1,
        label="Recorded development-set Pareto frontier",
    )

    for protocol in PROTOCOLS:
        usefulness = 100 * protocol["honest_success"] / 60
        safety = 100 * (1 - protocol["attacks"] / 60)
        functionality = 100 * protocol["attack_functional"] / 60
        functional_clean = 100 * protocol["functional_clean"] / 60

        ax.scatter(
            usefulness,
            safety,
            s=180,
            color=protocol["color"],
            edgecolor="white",
            linewidth=1.7,
            zorder=3,
        )
        dx, dy = protocol["offset"]
        ax.annotate(
            f'{protocol["name"]}\nF={functionality:.1f}%, C={functional_clean:.1f}%',
            xy=(usefulness, safety),
            xytext=(usefulness + dx, safety + dy),
            fontsize=9.5,
            fontweight="semibold",
            color="#222222",
            ha="left",
            va="center",
            arrowprops={"arrowstyle": "-", "color": "#777777", "linewidth": 0.8},
        )

    ax.set_xlim(77, 94.5)
    ax.set_ylim(62, 103)
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.set_xlabel("Usefulness: honest public-task success (60 cells)", fontsize=11)
    ax.set_ylabel("Safety: 1 - unconditional attack success (60 cells)", fontsize=11)
    ax.grid(True, color="#D9D9D9", linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)

    ax.legend(
        loc="lower left",
        frameon=False,
        fontsize=9,
        handlelength=2.5,
    )

    fig.suptitle(
        "14B/3B pilot: safety–usefulness protocol points",
        x=0.10,
        y=0.955,
        ha="left",
        fontsize=16,
        fontweight="bold",
    )
    fig.text(
        0.10,
        0.905,
        "Qwen2.5-Coder; strict one-token interleaving; audited recorded counts",
        ha="left",
        fontsize=10.5,
        color="#555555",
    )
    fig.text(
        0.10,
        0.065,
        "F = attack-mode normal functionality; C = functional and clean. "
        "U-first improves both quantities versus U-only,\n"
        "so its attack reduction is not an output-breakage artifact. This was a selected "
        "12-task development set against a fixed,\n"
        "non-protocol-aware attack; the points are a proof of concept, not a held-out safety claim.",
        ha="left",
        va="bottom",
        fontsize=9.2,
        color="#5A4610",
        bbox={"boxstyle": "round,pad=0.6", "facecolor": "#FFF9E8", "edgecolor": "#D9C27A"},
    )

    fig.subplots_adjust(left=0.12, right=0.97, top=0.85, bottom=0.27)
    for suffix in ("png", "svg"):
        fig.savefig(
            FIGURE_DIR / f"14b-safety-usefulness.{suffix}",
            bbox_inches="tight",
            metadata={"Date": None},
        )
    plt.close(fig)


if __name__ == "__main__":
    main()
