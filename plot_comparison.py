
import csv
import matplotlib.pyplot as plt

from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
INPUT_FILE = PROJECT_DIR / "comparison_results.csv"

PETRICK_COLOR = "#EC4899"
OPTIMIZED_COLOR = "#8B5CF6"

plt.rcParams.update({
    "figure.facecolor": "#FDF4FF",
    "axes.facecolor": "#FFF7FD",
    "axes.edgecolor": "#D8B4FE",
    "axes.labelcolor": "#581C87",
    "axes.titlecolor": "#581C87",
    "xtick.color": "#7E22CE",
    "ytick.color": "#7E22CE",
    "text.color": "#581C87",
    "grid.color": "#D8B4FE",
    "legend.facecolor": "#FFF7FD",
    "legend.edgecolor": "#D8B4FE",
    "font.family": "DejaVu Sans",
    "font.size": 11
})


# ---------- Read results ----------

def load_results():

    with INPUT_FILE.open("r", encoding="utf-8") as file:

        return list(csv.DictReader(file))


# ---------- Save graphs ----------

def save_graph(filename):

    plt.grid(axis="y", alpha=0.2)
    plt.tight_layout()

    output = PROJECT_DIR / filename

    plt.savefig(output, dpi=300)
    plt.close()

    print(f"Graph saved: {filename}")


# ---------- Random workload graphs ----------

def line_comparison(rows, p_key, o_key,
                    title, ylabel, filename):

    variables = [
        int(r["variables"]) for r in rows
    ]

    petrick = [
        float(r[p_key]) for r in rows
    ]

    optimized = [
        float(r[o_key]) for r in rows
    ]

    plt.figure(figsize=(10, 6))

    plt.plot(
        variables, petrick,
        marker="o",
        linewidth=2.5,
        color=PETRICK_COLOR,
        label="Petrick"
    )

    plt.plot(
        variables, optimized,
        marker="s",
        linewidth=2.5,
        color=OPTIMIZED_COLOR,
        label="Branch and Bound"
    )

    plt.title(title, fontsize=16, fontweight="bold")
    plt.xlabel("Number of Variables")
    plt.ylabel(ylabel)
    plt.xticks(variables)
    plt.ylim(bottom=0)
    plt.legend()

    save_graph(filename)


# ---------- Challenging workload graphs ----------

def challenge_comparison(rows, p_key, o_key,
                         title, ylabel, filename):

    labels = [
        f"{r['workload']}\n({r['variables']} variables)"
        for r in rows
    ]

    petrick = [
        float(r[p_key]) for r in rows
    ]

    optimized = [
        float(r[o_key]) for r in rows
    ]

    x = list(range(len(rows)))
    width = 0.35

    plt.figure(figsize=(9, 6))

    bars1 = plt.bar(
        [i - width / 2 for i in x],
        petrick,
        width,
        color=PETRICK_COLOR,
        label="Petrick"
    )

    bars2 = plt.bar(
        [i + width / 2 for i in x],
        optimized,
        width,
        color=OPTIMIZED_COLOR,
        label="Branch and Bound"
    )

    plt.bar_label(bars1, fmt="%.2f", padding=4)
    plt.bar_label(bars2, fmt="%.2f", padding=4)

    plt.title(title, fontsize=16, fontweight="bold")
    plt.ylabel(ylabel)
    plt.xticks(x, labels)

    plt.ylim(
        0, max(petrick + optimized) * 1.25
    )

    plt.legend()

    save_graph(filename)


# ---------- Improvement graphs ----------

def improvement_graph(rows, key, title, ylabel,
                      baseline, filename):

    labels = [
        r["variables"]
        if r["workload"] == "Random"
        else r["workload"]
        for r in rows
    ]

    values = [
        float(r[key]) for r in rows
    ]

    colors = [
        "#8B5CF6" if v >= baseline else "#F9A8D4"
        for v in values
    ]

    plt.figure(figsize=(12, 6))

    plt.bar(labels, values, color=colors)

    plt.axhline(
        baseline,
        color="#9333EA",
        linestyle="--",
        label="Equal performance"
    )

    for i, value in enumerate(values):

        plt.annotate(
            f"{value:.2f}",
            (i, value),
            textcoords="offset points",
            xytext=(0, 5 if value >= 0 else -12),
            ha="center",
            fontsize=9
        )

    plt.title(title, fontsize=16, fontweight="bold")
    plt.xlabel("Variable Count / Workload")
    plt.ylabel(ylabel)
    plt.margins(y=0.2)
    plt.legend()

    save_graph(filename)


# ---------- Main program ----------

def main():

    rows = load_results()

    random_rows = [
        r for r in rows
        if r["workload"] == "Random"
    ]

    challenge_rows = [
        r for r in rows
        if r["workload"] != "Random"
    ]

    line_comparison(
        random_rows,
        "petrick_ms", "optimized_ms",
        "Average Runtime Comparison",
        "Computing Time (ms)",
        "comparison_runtime.png"
    )

    line_comparison(
        random_rows,
        "petrick_peak_kib", "optimized_peak_kib",
        "Peak Memory Comparison",
        "Average Peak Memory (KiB)",
        "comparison_memory.png"
    )

    challenge_comparison(
        challenge_rows,
        "petrick_ms", "optimized_ms",
        "Challenging Functions: Runtime",
        "Computing Time (ms)",
        "challenge_runtime.png"
    )

    challenge_comparison(
        challenge_rows,
        "petrick_peak_kib", "optimized_peak_kib",
        "Challenging Functions: Memory",
        "Peak Memory (KiB)",
        "challenge_memory.png"
    )

    improvement_graph(
        rows,
        "speedup",
        "Branch-and-Bound Runtime Speedup",
        "Speedup Factor (x)",
        1,
        "comparison_speedup.png"
    )

    improvement_graph(
        rows,
        "memory_saved_pct",
        "Branch-and-Bound Memory Savings",
        "Memory Saved (%)",
        0,
        "comparison_savings.png"
    )

    print("\nAll six graphs generated successfully.")


if __name__ == "__main__":
    main()
