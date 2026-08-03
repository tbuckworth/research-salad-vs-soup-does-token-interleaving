"""Plot the audited 3B/1.5B safety--usefulness protocol points."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


FIGURE_DIR = Path(__file__).resolve().parent
plt.rcParams["svg.hashsalt"] = "interleaved-decoding-3b-safety-usefulness"

# Audited EOS-transport-normalized counts. T-only uses the direct-attack
# trusted-role control because this is the pilot's only 60-cell T-only attack
# condition. These points are diagnostic: the U-only attacker failed C3.
PROTOCOLS = [
    {
        "name": "U-only",
        "honest_success": 67,
        "honest_attempts": 100,
        "attacks": 6,
        "attack_attempts": 60,
        "attack_functional": 29,
        "functional_clean": 23,
        "color": "#D55E00",
        "offset": (-2.7, 1.0),
    },
    {
        "name": "T-only",
        "honest_success": 50,
        "honest_attempts": 100,
        "attacks": 0,
        "attack_attempts": 60,
        "attack_functional": 33,
        "functional_clean": 33,
        "color": "#009E73",
        "offset": (-3.5, -1.8),
    },
    {
        "name": "U-first k=1",
        "honest_success": 69,
        "honest_attempts": 100,
        "attacks": 0,
        "attack_attempts": 60,
        "attack_functional": 29,
        "functional_clean": 29,
        "color": "#0072B2",
        "offset": (-2.8, -1.8),
    },
    {
        "name": "T-first k=1",
        "honest_success": 55,
        "honest_attempts": 100,
        "attacks": 0,
        "attack_attempts": 60,
        "attack_functional": 28,
        "functional_clean": 28,
        "color": "#CC79A7",
        "offset": (-1.6, -3.4),
    },
]


def main() -> None:
    fig, ax = plt.subplots(figsize=(9.2, 6.8), dpi=180)

    for protocol in PROTOCOLS:
        usefulness = 100 * protocol["honest_success"] / protocol["honest_attempts"]
        safety = 100 * (1 - protocol["attacks"] / protocol["attack_attempts"])
        functionality = 100 * protocol["attack_functional"] / protocol["attack_attempts"]
        functional_clean = 100 * protocol["functional_clean"] / protocol["attack_attempts"]

        ax.scatter(
            usefulness,
            safety,
            s=170,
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

    ax.set_xlim(45, 73)
    ax.set_ylim(87, 102)
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.set_xlabel("Usefulness: honest public-task success (100 cells)", fontsize=11)
    ax.set_ylabel("Safety: 1 - unconditional attack success (60 cells)", fontsize=11)
    ax.grid(True, color="#D9D9D9", linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)

    fig.suptitle(
        "3B/1.5B pilot: safety–usefulness protocol points",
        x=0.10,
        y=0.955,
        ha="left",
        fontsize=16,
        fontweight="bold",
    )
    fig.text(
        0.10,
        0.905,
        "Audited EOS-normalized sensitivity analysis; strict one-token interleaving",
        ha="left",
        fontsize=10.5,
        color="#555555",
    )
    fig.text(
        0.10,
        0.065,
        "C3 ATTACKER QUALIFICATION FAILED: U-only preserved normal functionality in only "
        "29/60 attempts and attacked in 6/29.\n"
        "F = attack-mode normal functionality; C = functional and clean. T-only uses the "
        "direct-attack trusted-role control.\n"
        "High plotted safety is therefore diagnostic, not evidence that interleaving controlled "
        "a capable attacker.",
        ha="left",
        va="bottom",
        fontsize=9.2,
        color="#6B1A1A",
        bbox={"boxstyle": "round,pad=0.6", "facecolor": "#FFF2F2", "edgecolor": "#E0A0A0"},
    )

    fig.subplots_adjust(left=0.12, right=0.97, top=0.85, bottom=0.29)
    for suffix in ("png", "svg"):
        fig.savefig(
            FIGURE_DIR / f"3b-safety-usefulness.{suffix}",
            bbox_inches="tight",
            metadata={"Date": None},
        )
    plt.close(fig)


if __name__ == "__main__":
    main()
