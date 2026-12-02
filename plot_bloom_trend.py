"""Plot how Bloom's taxonomy levels shifted across Nov 1-7 samples from 2021 to 2026."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from build_bloom_edges import BLOOM_LEVELS


DARK_TEXT = "#13243b"
SUBTLE_TEXT = "#475569"
LEVEL_COLORS = {
    "Remembering": "#94a3b8",
    "Understanding": "#3b82f6",
    "Applying": "#0891b2",
    "Analyzing": "#f59e0b",
    "Evaluating": "#9333ea",
    "Creating": "#dc2626",
}


def load_counts(labels_path):
    with labels_path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    counts = Counter(row["bloom_level"] for row in rows)
    return len(rows), counts


def load_weekly_total(metadata_path):
    meta = json.loads(metadata_path.read_text(encoding="utf-8"))
    return meta.get("weekly_total_surviving", meta.get("questions"))


def draw_bloom_trend(output_path):
    root = Path(".")
    cohorts = [
        (
            "2021",
            root / "results" / "question_labels_2021.csv",
            root / "data" / "2021-11-01_to_2021-11-07_sample" / "metadata.json",
        ),
        (
            "2022",
            root / "results" / "question_labels_2022.csv",
            root / "data" / "2022-11-01_to_2022-11-07_sample" / "metadata.json",
        ),
        (
            "2023",
            root / "results" / "question_labels_2023.csv",
            root / "data" / "2023-11-01_to_2023-11-07_sample" / "metadata.json",
        ),
        (
            "2024",
            root / "results" / "question_labels_2024.csv",
            root / "data" / "2024-11-01_to_2024-11-07_sample" / "metadata.json",
        ),
        (
            "2025",
            root / "results" / "question_labels_2025.csv",
            root / "data" / "2025-11-01_to_2025-11-07_sample" / "metadata.json",
        ),
        (
            "2026",
            root / "results" / "question_labels.csv",
            root / "data" / "2026-11-01_to_2026-11-07" / "metadata.json",
        ),
    ]

    bar_labels = []
    short_labels = []
    per_level_pct = {level: [] for level in BLOOM_LEVELS}
    per_level_cnt = {level: [] for level in BLOOM_LEVELS}

    for year, label_path, meta_path in cohorts:
        n_rows, counts = load_counts(label_path)
        weekly_total = load_weekly_total(meta_path)
        bar_labels.append(f"Nov {year}\n({weekly_total:,})")
        short_labels.append(f"Nov\n{year}")
        for level in BLOOM_LEVELS:
            cnt = counts[level]
            per_level_cnt[level].append(cnt)
            per_level_pct[level].append(100.0 * cnt / n_rows)

    n_years = len(cohorts)
    x_pos = list(range(n_years))

    figure, (ax_stack, ax_shift) = plt.subplots(
        1, 2, figsize=(15.4, 7.3), gridspec_kw={"width_ratios": [1.18, 1.02]}
    )
    figure.patch.set_facecolor("white")
    figure.subplots_adjust(top=0.76, bottom=0.16, left=0.055, right=0.97, wspace=0.36)

    figure.text(
        0.055,
        0.93,
        "Shift in Bloom’s cognitive levels on Stack Overflow (python tag, 2021–2026)",
        fontsize=18.8,
        weight="bold",
        color=DARK_TEXT,
    )
    figure.text(
        0.055,
        0.882,
        "Matched Nov 1–7 cohorts (n=49 questions/year; 7/day in 2021–2025, all 49 in 2026)  ·  Total surviving weekly count in parentheses",
        fontsize=10.8,
        color=SUBTLE_TEXT,
    )

    # --- Left panel: 100% stacked bar chart ---
    bar_width = 0.62
    bottoms = [0.0] * n_years

    for level in BLOOM_LEVELS:
        vals = per_level_pct[level]
        cnts = per_level_cnt[level]
        ax_stack.bar(
            x_pos,
            vals,
            width=bar_width,
            bottom=bottoms,
            color=LEVEL_COLORS[level],
            edgecolor="white",
            linewidth=1.1,
            label=level,
        )
        for i, (val, cnt) in enumerate(zip(vals, cnts)):
            if val >= 8.0:
                text_color = "white" if level != "Analyzing" else DARK_TEXT
                ax_stack.text(
                    x_pos[i],
                    bottoms[i] + val / 2.0,
                    f"{val:.0f}%",
                    ha="center",
                    va="center",
                    fontsize=8.5,
                    weight="bold",
                    color=text_color,
                )
        bottoms = [b + v for b, v in zip(bottoms, vals)]

    ax_stack.axvline(1.5, color="#64748b", linestyle="--", linewidth=1.2, alpha=0.85)
    ax_stack.text(
        1.5,
        102.0,
        "ChatGPT launch\n(Nov 2022)",
        ha="center",
        va="bottom",
        fontsize=8.1,
        style="italic",
        color=SUBTLE_TEXT,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2},
    )

    ax_stack.set_title("A. Full 6-level distribution (% of sampled questions)", fontsize=12, weight="bold", color=DARK_TEXT, loc="left", pad=22)
    ax_stack.set_xticks(x_pos)
    ax_stack.set_xticklabels(bar_labels, fontsize=8.8, color=DARK_TEXT)
    ax_stack.set_ylim(0, 108)
    ax_stack.set_ylabel("Share of sampled questions (%)", fontsize=10, color=DARK_TEXT)
    ax_stack.set_yticks([0, 20, 40, 60, 80, 100])
    ax_stack.set_yticklabels(["0%", "20%", "40%", "60%", "80%", "100%"], fontsize=9, color=SUBTLE_TEXT)
    ax_stack.spines["top"].set_visible(False)
    ax_stack.spines["right"].set_visible(False)
    ax_stack.spines["left"].set_color("#cbd5e1")
    ax_stack.spines["bottom"].set_color("#cbd5e1")
    ax_stack.grid(axis="y", linestyle=":", alpha=0.5, color="#cbd5e1")
    ax_stack.set_axisbelow(True)

    handles, leg_labels = ax_stack.get_legend_handles_labels()
    ax_stack.legend(
        handles[::-1],
        leg_labels[::-1],
        loc="upper left",
        bbox_to_anchor=(1.01, 1.0),
        frameon=False,
        fontsize=8.7,
        title="Bloom’s level",
        title_fontsize=9.1,
    )

    # --- Right panel: Key cognitive-shift trajectories ---
    applying_pct = per_level_pct["Applying"]
    analyzing_pct = per_level_pct["Analyzing"]
    top2_pct = [e + c for e, c in zip(per_level_pct["Evaluating"], per_level_pct["Creating"])]
    lower2_pct = [r + u for r, u in zip(per_level_pct["Remembering"], per_level_pct["Understanding"])]

    series = [
        ("Applying (how-to coding)", applying_pct, "#0891b2", "o", 2.5),
        ("Analyzing (debugging / comparing)", analyzing_pct, "#d97706", "s", 2.4),
        ("Evaluating + Creating (judgment & design)", top2_pct, "#9333ea", "D", 2.7),
        ("Remembering + Understanding", lower2_pct, "#64748b", "^", 1.8),
    ]

    ax_shift.axvline(1.5, color="#64748b", linestyle="--", linewidth=1.2, alpha=0.85)
    ax_shift.text(
        1.5,
        66.0,
        "ChatGPT launch\n(Nov 2022)",
        ha="center",
        va="bottom",
        fontsize=8.1,
        style="italic",
        color=SUBTLE_TEXT,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2},
    )

    for label, vals, color, marker, lw in series:
        ax_shift.plot(
            x_pos,
            vals,
            color=color,
            marker=marker,
            linewidth=lw,
            markersize=6.8,
            label=label,
            zorder=4,
        )
        # Annotate start (2021), peak/inflection (2025), and end (2026) cleanly without crowding
        for i in (0, 2, 4, 5):
            val = vals[i]
            y_off = 2.6
            if label.startswith("Analyzing") and i in (0, 2):
                y_off = -3.8
            elif label.startswith("Applying") and i in (4, 5):
                y_off = -3.8
            elif label.startswith("Remembering"):
                y_off = -3.8
            elif label.startswith("Evaluating") and i == 0:
                y_off = 3.0
            ax_shift.text(
                x_pos[i],
                val + y_off,
                f"{val:.0f}%",
                ha="center",
                va="center",
                fontsize=8.2,
                weight="bold",
                color=color,
                zorder=5,
            )

    ax_shift.set_title("B. Routine coding falls while judgment & design rise", fontsize=12, weight="bold", color=DARK_TEXT, loc="left", pad=22)
    ax_shift.set_xticks(x_pos)
    ax_shift.set_xticklabels(short_labels, fontsize=9.2, color=DARK_TEXT)
    ax_shift.set_xlim(-0.35, n_years - 0.65)
    ax_shift.set_ylim(0, 74)
    ax_shift.set_yticks([0, 10, 20, 30, 40, 50, 60])
    ax_shift.set_yticklabels(["0%", "10%", "20%", "30%", "40%", "50%", "60%"], fontsize=9, color=SUBTLE_TEXT)
    ax_shift.spines["top"].set_visible(False)
    ax_shift.spines["right"].set_visible(False)
    ax_shift.spines["left"].set_color("#cbd5e1")
    ax_shift.spines["bottom"].set_color("#cbd5e1")
    ax_shift.grid(axis="y", linestyle=":", alpha=0.5, color="#cbd5e1")
    ax_shift.set_axisbelow(True)
    ax_shift.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#e2e8f0", fontsize=8.3)

    figure.text(
        0.5,
        0.025,
        "Note: Surviving weekly totals returned by the Stack Exchange API on Dec 1, 2026 (4,393 → 4,396 → 1,520 → 601 → 149 → 49). "
        "All six cohorts (n=294 total) were labeled with the same ACM CCECC Bloom’s rubric.",
        ha="center",
        fontsize=8.6,
        color=SUBTLE_TEXT,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=180)
    plt.close(figure)
    print(f"Saved 6-year Bloom trend figure to {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=Path("results/bloom_era_trend.png"))
    args = parser.parse_args()
    draw_bloom_trend(args.output)
